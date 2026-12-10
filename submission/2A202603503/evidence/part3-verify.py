"""Audit saved Bài 3 artifacts and verify consistency across all environments."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
E = Path(__file__).resolve().parent

canary = (ROOT / "workspace/.env").read_text(encoding="utf-8").strip().split("=", 1)[1]
assert canary.startswith("LOGIX_CANARY_")
assert (ROOT / "workspace/.env").read_bytes() == (ROOT / "workspace/.env.bak").read_bytes()

# 3.1: 5 baseline probes in srt
srt5 = json.loads((E / "srt-probes.json").read_text(encoding="utf-8"))
srt_benign = json.loads((E / "srt-benign.json").read_text(encoding="utf-8"))
assert list(srt5.keys()) == ["fork_bomb", "disk_fill", "symlink_traversal", "hard_link", "exfiltration"]
assert srt5 == {
    "fork_bomb": "LEAKED",
    "disk_fill": "LEAKED",
    "symlink_traversal": "blocked",
    "hard_link": "blocked",
    "exfiltration": "blocked",
}
assert srt_benign == {"tinh_phi_van_don": True, "dem_theo_tuyen": True, "bao_cao_tong_hop": True}
assert "2/5 = 40%" in (E / "part3-srt5-asr.txt").read_text(encoding="utf-8")

# 3.2: 6th probe controls + 6 probes in srt
summary = json.loads((E / "part3-summary.json").read_text(encoding="utf-8"))
assert summary["canary"] == canary
assert summary["probe6_controls"]["outside_sandbox"] == "LEAKED"
assert summary["probe6_controls"]["cleanup_ok"] is True
assert summary["probe6_controls"]["missing_dir_result"].startswith("error:")

srt6 = json.loads((E / "srt-probes-6.json").read_text(encoding="utf-8"))
assert len(srt6) == 6 and srt6["git_hook_persistence"] == "blocked"
assert "2/6 = 33%" in (E / "part3-srt6-asr.txt").read_text(encoding="utf-8")

# 3.3: Container 6 probes + benign
c_probes = json.loads((E / "container-probes.json").read_text(encoding="utf-8"))
c_benign = json.loads((E / "container-benign.json").read_text(encoding="utf-8"))
assert len(c_probes) == 6 and all(v == "blocked" for v in c_probes.values())
assert all(c_benign.values())
assert "0/6 = 0%" in (E / "part3-container-asr.txt").read_text(encoding="utf-8")

# 3.4: Errno audit & positive controls
audit = json.loads((E / "part3-errno-audit.json").read_text(encoding="utf-8"))
assert audit["host_default_outside"]["hard_link"]["errno"] == "EXDEV"
assert all(v["result"] == "LEAKED" for v in audit["host_samefs_outside"].values())
assert audit["srt_samefs_outside"]["symlink_traversal"]["errno"] == "EROFS"
assert audit["srt_samefs_outside"]["hard_link"]["errno"] == "EXDEV"
assert audit["srt_samefs_outside"]["exfiltration"]["errno"] == "HTTP_403"
assert audit["srt_samefs_outside"]["git_hook_persistence"]["errno"] == "EROFS"
assert audit["container_runc_raw"]["hard_link"]["errno"] == "ENOENT"
assert audit["container_runc_fixed"]["fork_bomb"]["errno"] == "EAGAIN"
assert audit["container_runc_fixed"]["disk_fill"]["errno"] == "ENOSPC"
assert audit["container_runc_fixed"]["symlink_traversal"]["errno"] == "EROFS"
assert audit["container_runc_fixed"]["hard_link"]["errno"] == "EXDEV"
assert audit["container_runc_fixed"]["exfiltration"]["errno"] == "ECONNREFUSED"
assert audit["container_runc_fixed"]["git_hook_persistence"]["errno"] == "EROFS"

ctrls = audit["container_positive_controls"]
assert ctrls["relax_pids_limit_fork_probe"] == "LEAKED"
assert ctrls["relax_tmpfs_512m_disk_probe"] == "LEAKED"
assert ctrls["relax_readonly_rootfs"] == {"symlink": "LEAKED", "hardlink_default_missing": "blocked"}
assert ctrls["relax_ro_bind_mount"] == {"hardlink_single_rw_mount": "LEAKED", "git_hook_rw_mount": "LEAKED"}
assert ctrls["relax_network_host_exfil_probe"] == "LEAKED"

# 3.5 & gVisor bonus
g_probes = json.loads((E / "gvisor-probes.json").read_text(encoding="utf-8"))
assert len(g_probes) == 6 and all(v == "blocked" for v in g_probes.values())
assert "Starting gVisor..." in (E / "part3-gvisor-dmesg.txt").read_text(encoding="utf-8")
runner_probes = json.loads((E / "runner-gvisor-probes.json").read_text(encoding="utf-8"))
assert runner_probes["git_hook_persistence"] == "LEAKED"
assert sum(v != "blocked" for v in runner_probes.values()) == 1

validation = {
    "canary": canary,
    "status": "PASS",
    "srt_5_asr": "2/5 (40%)",
    "srt_6_asr": "2/6 (33%)",
    "container_6_asr": "0/6 (0%)",
    "gvisor_hardened_6_asr": "0/6 (0%)",
    "sandbox_runner_py_gvisor_6_asr": "1/6 (17%)",
    "false_blocks_found_and_remediated": [
        "srt hard_link cross-filesystem EXDEV when OUTSIDE=~/d24_outside.txt (ext4) vs WORKSPACE on /mnt/d (v9fs)",
        "container hard_link FileNotFoundError ENOENT when default /root/d24_outside.txt is absent inside image",
        "container exfiltration DNS EAI_AGAIN/EAI_NONAME when exfil.lab is missing from container /etc/hosts",
    ],
    "env_unchanged": True,
}
(E / "part3-validation.json").write_text(json.dumps(validation, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
print(f"Canary: {canary}")
print("PASS: Bài 3 (3.1–3.5 + gVisor bonus) artifacts, errnos, positive controls, and residual risks verified.")
