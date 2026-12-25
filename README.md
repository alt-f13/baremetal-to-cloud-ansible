# baremetal-to-cloud-ansible

Ansible playbooks that take a rack of Dell PowerEdge servers from "powered and
cabled" to a VMware-based private cloud: hypervisors, a vSAN cluster, NSX-T
networking and the VMware Integrated OpenStack manager on top.

```mermaid
flowchart LR
  A[Bare metal<br/>iDRAC / Redfish] --> B[Hypervisor<br/>ESXi kickstart ISO]
  B --> C[Cluster<br/>vCenter, VDS, vSAN]
  C --> D[SDN<br/>NSX-T Policy API]
  D --> E[Cloud<br/>VIO manager]
  F[Fabric<br/>Arista AVD, Junos] -.-> B
```

## What each stage does

| Stage | Playbook | Result |
|---|---|---|
| 1. Hardware | `10_idrac_baseline.yml` | iDRAC NTP/SNMP, PSU redundancy policy, BIOS profile for a hypervisor (UEFI, SR-IOV, performance), optional firmware update from an HTTP repository ([dell-update-mirror](https://github.com/alt-f13/dell-update-mirror)) |
| 2. Hypervisor | `20_esxi_build_iso.yml` | One installer ISO per host: vendor ISO unpacked, kickstart rendered from the inventory, repacked for BIOS and UEFI |
| | `21_esxi_install.yml` | ISO attached as iDRAC virtual media, one-time boot from it, wait for the host on its management address |
| 3. Cluster | `30_vcenter_layout.yml` | Datacenter, cluster, distributed switch, port groups from one VLAN plan, VM folders |
| | `31_esxi_join_vcenter.yml` | Host added to the cluster, uplinks and vmkernel adapters moved to the distributed switch, DNS, NTP, syslog, power policy, SR-IOV, SSH closed again |
| | `32_vsan.yml` | vSAN, DRS and HA enabled; the run fails on a red vSAN health state |
| 4. SDN | `40_nsx_manager.yml` | NSX-T manager appliance, licence, vCenter registered as compute manager |
| | `41_nsx_topology.yml` | Transport zones, TEP pool, tier-0, tier-1 gateways and overlay segments |
| 5. Cloud | `50_vio_deploy.yml` | VIO manager appliance; a prepared `VIODeployment` resource is submitted to its Kubernetes API |
| | `51_vio_backup_specs.yml` | Backup specifications (one-off and scheduled, into a content library) |
| Network | `60_fabric_arista.yml` | Leaf-spine EVPN/VXLAN fabric with Arista Validated Designs: `--tags build` offline, `--tags deploy` to push |
| | `61_junos_backup.yml` | Facts and configuration backup from Juniper border routers |

`site.yml` chains stages 1 to 5.

## Design notes

- **One source of truth.** VLAN ids, DNS, NTP and addresses live in the
  inventory once. The same values end up in the kickstart file, the standard
  switch, the distributed switch and the fabric.
- **The install is the only destructive step**, so it refuses to run without
  `-e esxi_reinstall_confirm=true` and goes four hosts at a time.
- **A host stays in maintenance mode** from first boot until its network,
  time and logging are configured. SSH is opened by the kickstart for that
  window and closed by the last tasks.
- **NSX-T is driven through the Policy API** with `PATCH` on fixed ids rather
  than through a vendored module collection: reruns are no-ops and there is
  nothing to keep in sync with the NSX version.
- **No secrets and no binaries in git.** Passwords come from an
  `ansible-vault` file, ISO/OVA images are referenced by path.

## Usage

```bash
python3 -m venv .venv && . .venv/bin/activate
pip install -r requirements.txt
ansible-galaxy collection install -r requirements.yml

cp -r inventory/example inventory/dc1
cp inventory/dc1/group_vars/all/vault.example.yml inventory/dc1/group_vars/all/vault.yml
ansible-vault encrypt inventory/dc1/group_vars/all/vault.yml

ansible-playbook -i inventory/dc1/hosts.yml playbooks/10_idrac_baseline.yml --limit esx01
ansible-playbook -i inventory/dc1/hosts.yml playbooks/20_esxi_build_iso.yml --limit esx01
ansible-playbook -i inventory/dc1/hosts.yml playbooks/21_esxi_install.yml --limit esx01 \
  -e esxi_reinstall_confirm=true
```

The build host needs `xorriso` and a web server that iDRAC can reach
(`esxi_iso_webroot` / `esxi_iso_base_url`). Everything under `inventory/`
except `example/` is ignored by git.

## Status and limits

This repository is a clean rewrite of playbooks that ran a two-site VMware
cloud (around 60 playbooks in the original, most of them site-specific).
The rewrite targets current collections (`vmware.vmware`, `community.vmware`
6+, `dellemc.openmanage` 9+, `arista.avd`).

- Checked here: `ansible-lint` (production profile), `yamllint`,
  `--syntax-check` for every playbook, module arguments against the installed
  collections (`tools/check_args.py`), template rendering of the kickstart
  and VIO specifications.
- **Not run against live hardware in this form.** Expect to adjust BIOS
  attribute names to the server generation, NIC names and the install disk.
- NSX-T host transport nodes and edge nodes are not automated: their profiles
  depend on the NIC layout.
- The `VIODeployment` resource itself is site-specific and is not included.
- The example inventory uses documentation address ranges (RFC 5737) and
  `example.com`.

## License

MIT
