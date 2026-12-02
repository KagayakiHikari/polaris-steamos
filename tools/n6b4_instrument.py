from pathlib import Path
import difflib

base = Path('/home/project-user/mix2s-steamos-build/src')
old, new = base/'sdm845-mainline-linux-N6-B2', base/'sdm845-mainline-linux-N6-B4'
out = Path('/mnt/c/polaris-project/artifacts/N6-B4-DSI-CCF-DIAG')
out.mkdir(parents=True, exist_ok=True)
patch = []

def edit(rel, fn):
    original = (old/rel).read_text()
    changed = fn(original)
    assert changed != original
    (new/rel).write_text(changed)
    patch.extend(difflib.unified_diff(original.splitlines(True), changed.splitlines(True), 'a/'+rel, 'b/'+rel))

def replace(s, a, b):
    assert s.count(a) == 1, (a[:80], s.count(a))
    return s.replace(a, b)

def ccf(s):
    start=s.index('static struct clk_core *__clk_set_parent_before(')
    end=s.index('static void __clk_set_parent_after(', start)
    chunk=s[start:end]
    chunk=replace(chunk, '\tstruct clk_core *old_parent = core->parent;', '''\tstruct clk_core *old_parent = core->parent;
\tbool n6_trace = strstr(core->name, "dsi") || strstr(core->name, "disp_cc") ||
\t\t(parent && strstr(parent->name, "dsi"));
\tint n6_rc;

\tif (n6_trace)
\t\tpr_info("N6B4_PARENT core=%s parent=%s old=%s flags=%lx prep=%u enable=%u rate=%lu\\n",
\t\t\tcore->name, parent ? parent->name : "none", old_parent ? old_parent->name : "none",
\t\t\tcore->flags, core->prepare_count, core->enable_count, core->rate);''')
    # Preserve the original ignored-return semantics; only record the result.
    for callee in ('old_parent', 'parent'):
        needle=f'\t\tclk_core_prepare_enable({callee});'
        chunk=chunk.replace(needle, f'\t\tn6_rc = clk_core_prepare_enable({callee});\n\t\tif (n6_trace)\n\t\t\tpr_info("N6B4_PARENT_PREP core=%s target={callee} rc=%d\\n", core->name, n6_rc);')
    s=s[:start]+chunk+s[end:]
    return replace(s, '\t\t\t__clk_set_parent_before(orphan, parent);', '''\t\t\tif (strstr(orphan->name, "dsi") || strstr(orphan->name, "disp_cc"))
\t\t\t\tpr_info("N6B4_ORPHAN name=%s parent=%s prep=%u enable=%u\\n", orphan->name, parent->name, orphan->prepare_count, orphan->enable_count);
\t\t\t__clk_set_parent_before(orphan, parent);''')

def pll(s):
    start=s.index('static int dsi_pll_10nm_vco_prepare(')
    end=s.index('static void dsi_pll_disable_sub(', start)
    chunk=s[start:end]
    chunk=replace(chunk, '\tint rc;\n', '\tint rc;\n\n\tdev_info(dev, "N6B4_VCO_PREP rate=%lu pll_on=%d\\n", pll_10nm->vco_current_rate, pll_10nm->phy->pll_on);\n')
    chunk=replace(chunk, 'error:\n\treturn rc;', 'error:\n\tdev_info(dev, "N6B4_VCO_RESULT rc=%d pll_on=%d\\n", rc, pll_10nm->phy->pll_on);\n\treturn rc;')
    return s[:start]+chunk+s[end:]

def host(s):
    s=replace(s, '\tif (!msg || !msm_host->power_on)\n\t\treturn -EINVAL;', '''\tif (!msg || !msm_host->power_on) {
\t\tdev_info(&msm_host->pdev->dev, "N6B4_XFER_REJECT id=%d msg=%d power_on=%d rc=-22\\n", msm_host->id, !!msg, msm_host->power_on);
\t\treturn -EINVAL;
\t}''')
    start=s.index('int msm_dsi_host_power_on(')
    end=s.index('int msm_dsi_host_power_off(', start)
    chunk=s[start:end]
    chunk=replace(chunk, '\tint ret = 0;', '\tint ret = 0;\n\n\tdev_info(&msm_host->pdev->dev, "N6B4_HOST_POWER_ENTER id=%d on=%d\\n", msm_host->id, msm_host->power_on);')
    chunk=replace(chunk, '\tmsm_host->power_on = true;', '\tmsm_host->power_on = true;\n\tdev_info(&msm_host->pdev->dev, "N6B4_HOST_POWER_READY id=%d\\n", msm_host->id);')
    chunk=replace(chunk, '\treturn ret;', '\tdev_info(&msm_host->pdev->dev, "N6B4_HOST_POWER_EXIT id=%d rc=%d\\n", msm_host->id, ret);\n\treturn ret;')
    return s[:start]+chunk+s[end:]

def manager(s):
    s=replace(s, '\tret = dsi_mgr_phy_enable(id, phy_shared_timings);', '\tpr_info("N6B4_BRIDGE_POWER id=%d\\n", id);\n\tret = dsi_mgr_phy_enable(id, phy_shared_timings);\n\tpr_info("N6B4_BRIDGE_PHY_RESULT id=%d rc=%d\\n", id, ret);')
    return s

edit('drivers/clk/clk.c', ccf)
edit('drivers/gpu/drm/msm/dsi/phy/dsi_phy_10nm.c', pll)
edit('drivers/gpu/drm/msm/dsi/dsi_host.c', host)
edit('drivers/gpu/drm/msm/dsi/dsi_manager.c', manager)
(out/'b4-only.patch').write_text(''.join(patch))
print('B4 diagnostic patch created: four source files; no functional return or sequencing change')
