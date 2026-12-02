from n5c_build import phase,s
phase('switchroot_diag',[s('07R',"( set -e; readlink /proc/1/exe; cat /run/m1.7c-state-supervisor.state; /bin/busybox tail -n 55 /run/m1.7c-switch-root.log )",['HANDOFF_'],5)])
