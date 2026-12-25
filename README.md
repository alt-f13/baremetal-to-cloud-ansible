# baremetal-to-cloud-ansible

Ansible playbooks that take a rack of Dell PowerEdge servers from "powered and
cabled" to a VMware-based private cloud: hypervisors, a vSAN cluster, NSX-T
networking and the VMware Integrated OpenStack manager on top, with the
Arista leaf-spine fabric next to it.

> **Кратко.** Автоматизация от голого железа до облака: iDRAC/Redfish →
> установка ESXi с kickstart → vCenter, VDS, vSAN → NSX-T → VMware Integrated
> OpenStack, плюс фабрика Arista EVPN/VXLAN и граф сети по LLDP. Чистая
> переписанная версия моих рабочих плейбуков 2023–2024 годов. Что работает
> без железа, CI прогоняет на каждом коммите, результат лежит в
> [`examples/`](examples/).

```mermaid
flowchart LR
  A["1. Hardware<br/>iDRAC / Redfish<br/>BIOS, firmware, inventory"] --> B["2. Hypervisor<br/>kickstart ISO, virtual media<br/>vendor drivers"]
  B --> C["3. Cluster<br/>vCenter, VDS, vSAN<br/>DRS, HA"]
  C --> D["4. SDN<br/>NSX-T manager, TEPs on VDS<br/>T0/T1, segments"]
  D --> E["5. Cloud<br/>VIO manager<br/>backups"]
  F["Fabric<br/>Arista AVD EVPN/VXLAN<br/>LLDP graph, Junos backup"] -.-> B
```

## What each stage does

| Stage | Playbook | Result |
|---|---|---|
| 1. Hardware | `10_idrac_baseline.yml` | iDRAC NTP/SNMP, PSU redundancy policy, BIOS profile for a hypervisor (UEFI, SR-IOV, performance), optional firmware update from a local repository ([dell-update-mirror](https://github.com/alt-f13/dell-update-mirror)) |
| | `11_hardware_inventory.yml` | Read-only Redfish inventory of the rack (model, service tag, BIOS, CPU, memory, disks, health) as Markdown and CSV; fails on a degraded server |
| 2. Hypervisor | `20_esxi_build_iso.yml` | One installer ISO per host: vendor ISO unpacked, kickstart rendered from the inventory, repacked for BIOS and UEFI |
| | `21_esxi_install.yml` | ISO attached as iDRAC virtual media, one-time boot from it, wait for the host on its management address |
| | `22_esxi_components.yml` | Vendor drivers and agents the stock image lacks (Dell add-on, iSM, perccli) from offline bundles; skips what is installed, reboots only when a component asks |
| 3. Cluster | `30_vcenter_layout.yml` | Datacenter, cluster, distributed switch, port groups from one VLAN plan, VM folders |
| | `31_esxi_join_vcenter.yml` | Host added to the cluster, uplinks and vmkernel adapters moved to the distributed switch, DNS, NTP, syslog, power policy, SR-IOV, IPv6 off, SSH closed again |
| | `32_vsan.yml` | vSAN, DRS and HA enabled; the run fails on a red vSAN health state |
| 4. SDN | `40_nsx_manager.yml` | NSX-T manager appliance, licence, vCenter registered as compute manager |
| | `41_nsx_topology.yml` | Transport zones, TEP pool, tier-0, tier-1 gateways and overlay segments |
| | `42_nsx_host_transport.yml` | Uplink profile, transport node profile on the existing VDS, transport node collection for the cluster; waits until NSX is installed on every host |
| 5. Cloud | `50_vio_deploy.yml` | VIO manager appliance; a prepared `VIODeployment` resource is submitted to its Kubernetes API |
| | `51_vio_backup_specs.yml` | Backup specifications (one-off and scheduled, into a content library) |
| Network | `60_fabric_arista.yml` | Leaf-spine EVPN/VXLAN fabric with Arista Validated Designs: `--tags build` offline, `--tags deploy` to push |
| | `61_junos_backup.yml` | Facts and configuration backup from Juniper border routers |
| | `62_network_graph.yml` | Physical topology from LLDP on every switch, as Graphviz and SVG |

`site.yml` chains stages 1 to 5.

## What it produces without any hardware

CI runs `tools/render-examples.sh` against the example inventory and fails if
the committed output differs, so these files are what the code produces today:

- [`examples/fabric/configs/`](examples/fabric/configs/): full EOS configs for
  two spines and an MLAG leaf pair (eBGP underlay, EVPN overlay, VXLAN, the
  three ESXi hosts on trunk ports), built by `60_fabric_arista.yml --tags build`.
  [`examples/fabric/docs/`](examples/fabric/docs/) is the fabric documentation
  AVD writes alongside.
- [`examples/esxi/esx01-ks.cfg`](examples/esxi/esx01-ks.cfg): the kickstart
  file that goes into the installer ISO of one host.
- [`examples/inventory/hardware.md`](examples/inventory/hardware.md): the
  hardware report, rendered from a recorded Redfish answer
  ([`tests/fixtures/`](tests/fixtures/)).
- [`examples/network/lldp.svg`](examples/network/lldp.svg): the topology graph,
  rendered from recorded LLDP neighbours of the same fabric:

![LLDP topology of the example fabric](examples/network/lldp.svg)

## Design notes

- **One source of truth.** VLAN ids, DNS, NTP and addresses live in the
  inventory once. The same values end up in the kickstart file, the
  distributed switch, the NSX uplink profile and the fabric trunk ports.
- **The install is the only destructive step**, so it refuses to run without
  `-e esxi_reinstall_confirm=true` and goes four hosts at a time.
- **A host stays in maintenance mode** from first boot until its network,
  time and logging are configured. SSH is opened by the kickstart for that
  window (drivers go in over it) and closed by the last tasks.
- **No reboot inside the kickstart.** The install playbook moves on as soon as
  the host answers; changes that need a reboot (IPv6, some drivers) are made
  later, the reboot is explicit and the playbook waits for the host to come
  back.
- **NSX-T is driven through its API** (`PATCH`/`PUT` on fixed ids) rather
  than through a vendored module collection: reruns are no-ops and there is
  nothing to keep in sync with the NSX version. NSX runs on the existing VDS,
  no N-VDS.
- **No secrets and no binaries in git.** Passwords come from an
  `ansible-vault` file, ISO/OVA images and driver bundles are referenced by
  path or URL.

## Usage

```bash
python3 -m venv .venv && . .venv/bin/activate
pip install -r requirements.txt
ansible-galaxy collection install -r requirements.yml

# offline: fabric configs, kickstart, reports and graph into examples/
tools/render-examples.sh

# a real site
cp -r inventory/example inventory/dc1
cp inventory/dc1/group_vars/all/vault.example.yml inventory/dc1/group_vars/all/vault.yml
ansible-vault encrypt inventory/dc1/group_vars/all/vault.yml

ansible-playbook -i inventory/dc1/hosts.yml playbooks/11_hardware_inventory.yml
ansible-playbook -i inventory/dc1/hosts.yml playbooks/10_idrac_baseline.yml --limit esx01
ansible-playbook -i inventory/dc1/hosts.yml playbooks/20_esxi_build_iso.yml --limit esx01
ansible-playbook -i inventory/dc1/hosts.yml playbooks/21_esxi_install.yml --limit esx01 \
  -e esxi_reinstall_confirm=true
ansible-playbook -i inventory/dc1/hosts.yml playbooks/22_esxi_components.yml --limit esx01
```

The build host needs `xorriso` and a web server that iDRAC and the hosts can
reach (`esxi_iso_webroot` / `esxi_iso_base_url`, `esxi_depot_base_url`), and
its SSH public key in `esxi_ssh_public_keys`. Everything under `inventory/`
except `example/` is ignored by git.

## Status and limits

This repository is a clean rewrite (December 2026) of playbooks I wrote and
ran in 2023–2024 for a two-site VMware cloud, around 60 of them, most
site-specific. That working repository started from a public bare-metal ESXi
example and VMware's NSX-T sample playbooks and held site addresses and
credentials, so it stays private; nothing from it or from those samples is
copied here. The rewrite targets current collections (`vmware.vmware`,
`community.vmware` 6+, `dellemc.openmanage` 9+, `arista.avd` 6.5).

- Checked on every commit: `ansible-lint` (production profile), `yamllint`,
  `--syntax-check` for every playbook, module arguments against the installed
  collections (`tools/check_args.py`), and the offline run above.
- **Not run against live hardware in this form.** Expect to adjust BIOS
  attribute names to the server generation, NIC names, the install disk and
  the component names of the driver bundles.
- NSX edge nodes are not automated: their sizing and uplinks depend on the
  site.
- The `VIODeployment` resource itself is site-specific and is not included.
- The example inventory uses documentation address ranges (RFC 5737) and
  `example.com`.

## License

MIT
