from pathlib import Path
import difflib
src=Path('/home/project-user/mix2s-steamos-build/src/sdm845-mainline-linux-N6-B4')
rel='drivers/gpu/drm/panel/panel-novatek-nt35596s.c'
p=src/rel
a=p.read_text()
needle='\tdrm_panel_init(&pinfo->base, dev, &panel_funcs, DRM_MODE_CONNECTOR_DSI);'
assert a.count(needle)==1 and 'prepare_prev_first' not in a
b=a.replace(needle,needle+'\n\tpinfo->base.prepare_prev_first = true;')
out=Path('/mnt/c/polaris-project/artifacts/N6-B5-PANEL-PREPARE-ORDER')
out.mkdir(exist_ok=True)
(out/'b5-only.patch').write_text(''.join(difflib.unified_diff(a.splitlines(True),b.splitlines(True),'a/'+rel,'b/'+rel)))
(out/'panel-before.c').write_text(a)
p.write_text(b)
(out/'panel-after.c').write_text(b)
print('One functional line added; ongoing B4 source/build workspace reused; immutable B4 artifacts preserved.')
