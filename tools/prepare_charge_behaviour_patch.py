#!/usr/bin/env python3
"""Prepare an isolated qcom_smbx charge-behaviour candidate; never edit input."""
import argparse
import difflib
import hashlib
import json
from pathlib import Path

p = argparse.ArgumentParser()
p.add_argument('--source', type=Path, required=True)
p.add_argument('--output', type=Path, required=True)
a = p.parse_args()
before = a.source.read_text()
after = before

def replace(old, new):
    global after
    if after.count(old) != 1:
        raise SystemExit('source context changed; review required: ' + old[:70])
    after = after.replace(old, new, 1)

replace('static enum power_supply_property smb_properties[] = {\n',
        'static enum power_supply_property smb_properties[] = {\n\tPOWER_SUPPLY_PROP_CHARGE_BEHAVIOUR,\n')
replace('static int smb_get_property(struct power_supply *psy,', '''static int smb_get_charge_behaviour(struct smb_chip *chip, int *val)
{
	unsigned int reg;
	int rc;

	rc = regmap_read(chip->regmap, chip->base + CHARGING_ENABLE_CMD, &reg);
	if (rc)
		return rc;
	*val = reg & CHARGING_ENABLE_CMD_BIT ?
		POWER_SUPPLY_CHARGE_BEHAVIOUR_AUTO :
		POWER_SUPPLY_CHARGE_BEHAVIOUR_INHIBIT_CHARGE;
	return 0;
}

static int smb_get_property(struct power_supply *psy,''')
replace('\tcase POWER_SUPPLY_PROP_MANUFACTURER:\n',
        '\tcase POWER_SUPPLY_PROP_CHARGE_BEHAVIOUR:\n\t\treturn smb_get_charge_behaviour(chip, &val->intval);\n\tcase POWER_SUPPLY_PROP_MANUFACTURER:\n')
replace('''	switch (psp) {
	case POWER_SUPPLY_PROP_STATUS:
		return regmap_update_bits(chip->regmap, chip->base + USBIN_CMD_IL,''', '''	switch (psp) {
	case POWER_SUPPLY_PROP_CHARGE_BEHAVIOUR:
		if (val->intval != POWER_SUPPLY_CHARGE_BEHAVIOUR_AUTO &&
		    val->intval != POWER_SUPPLY_CHARGE_BEHAVIOUR_INHIBIT_CHARGE)
			return -EINVAL;
		return regmap_update_bits(chip->regmap,
					  chip->base + CHARGING_ENABLE_CMD,
					  CHARGING_ENABLE_CMD_BIT,
			val->intval == POWER_SUPPLY_CHARGE_BEHAVIOUR_AUTO ?
			CHARGING_ENABLE_CMD_BIT : 0);
	case POWER_SUPPLY_PROP_STATUS:
		return regmap_update_bits(chip->regmap, chip->base + USBIN_CMD_IL,''')
replace('''	case POWER_SUPPLY_PROP_STATUS:
	case POWER_SUPPLY_PROP_CURRENT_MAX:
		return 1;''', '''	case POWER_SUPPLY_PROP_CHARGE_BEHAVIOUR:
	case POWER_SUPPLY_PROP_STATUS:
	case POWER_SUPPLY_PROP_CURRENT_MAX:
		return 1;''')
replace('static const struct power_supply_desc smb_psy_desc = {\n',
        'static const struct power_supply_desc smb_psy_desc = {\n\t.charge_behaviours = BIT(POWER_SUPPLY_CHARGE_BEHAVIOUR_AUTO) |\n\t\tBIT(POWER_SUPPLY_CHARGE_BEHAVIOUR_INHIBIT_CHARGE),\n')
if a.output.exists():
    raise SystemExit('refusing existing output')
a.output.mkdir(parents=True)
(a.output / 'qcom_smbx.c').write_text(after)
patch = ''.join(difflib.unified_diff(before.splitlines(True), after.splitlines(True),
        fromfile='a/drivers/power/supply/qcom_smbx.c',
        tofile='b/drivers/power/supply/qcom_smbx.c'))
(a.output / 'qcom-smbx-charge-behaviour.patch').write_text(patch)
(a.output / 'PROVENANCE.json').write_text(json.dumps({
    'source': str(a.source), 'source_sha256': hashlib.sha256(a.source.read_bytes()).hexdigest(),
    'candidate_sha256': hashlib.sha256(after.encode()).hexdigest(),
    'status': 'HOST_CANDIDATE_ONLY_NOT_BUILT_NOT_DEPLOYED',
    'scope': 'charge behaviour API only; no probe/init/USB input/limits/thermal changes',
    'warning': 'AUTO permits the existing charger algorithm; it does not enforce a battery safety policy',
}, indent=2) + '\n')
