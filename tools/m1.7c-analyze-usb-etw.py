import sys, json, struct
import xml.etree.ElementTree as ET
from pathlib import Path

ns = '{http://schemas.microsoft.com/win/2004/08/events/event}'
root = ET.parse(sys.argv[1]).getroot()
events = []
for e in root:
    s = e.find(ns+'System')
    d = e.find(ns+'EventData')
    fields = {}
    if d is not None:
        for node in d:
            fields.setdefault(node.get('Name'), []).append(node.text or '')
    events.append(dict(time=s.find(ns+'TimeCreated').get('SystemTime'),
                       provider=s.find(ns+'Provider').get('Name'),
                       id=int(s.findtext(ns+'EventID')), fields=fields))

devices = []
for e in events:
    f=e['fields']
    if 'fid_DeviceDescriptor' not in f: continue
    raw=bytes.fromhex(f['fid_DeviceDescriptor'][0])
    if raw[8:12] != bytes.fromhex('d11804d0'): continue
    cfg=bytes(int(x) for x in f.get('fid_ConfigurationDescriptor', []))
    descriptors=[]
    pos=0
    while pos+2 <= len(cfg):
        size=cfg[pos]
        if size < 2 or pos+size > len(cfg): raise ValueError('Invalid configuration descriptor')
        descriptors.append(dict(offset=pos,type=cfg[pos+1],hex=cfg[pos:pos+size].hex()))
        pos+=size
    devices.append(dict(time=e['time'],handle=f['fid_UsbDevice'][0],configuration=cfg.hex(),descriptors=descriptors))

handles={d['handle'] for d in devices}
controls=[]
for e in events:
    f=e['fields']
    if f.get('fid_UsbDevice',[''])[0] not in handles: continue
    if e['provider'] != 'Microsoft-Windows-USB-UCX': continue
    for key, values in f.items():
        if key not in ('fid_UCX_URB_CONTROL_TRANSFER','fid_UCX_URB_CONTROL_TRANSFER_EX'): continue
        blob=bytes.fromhex(values[0])
        if len(blob) < 136: continue
        setup=blob[128:136]
        bm,request,value,index,length=struct.unpack('<BBHHH',setup)
        controls.append(dict(time=e['time'],event=e['id'],setup=setup.hex(),bmRequestType=bm,
                             request=request,index=index,requested=length,
                             transferred=struct.unpack_from('<I',blob,36)[0],
                             usbdStatus=hex(struct.unpack_from('<I',blob,4)[0]),
                             ntstatus=f.get('fid_IRP_NtStatus'),
                             extra={k:v for k,v in f.items() if 'Buffer' in k or 'Data' in k}))
result=dict(devices=devices,controls=controls)
out=Path(sys.argv[1]).with_name('d004-analysis.json')
out.write_text(json.dumps(result,indent=2))
for d in devices:
    print('D004',d['time'],d['handle'])
    for desc in d['descriptors']:
        if desc['type'] in (11,4,5): print('DESCRIPTOR',desc)
for c in controls:
    if c['bmRequestType'] in (0x21,0xa1) and c['request'] in (0,1): print('RNDIS_CONTROL',json.dumps(c))
print('Saved',out)
