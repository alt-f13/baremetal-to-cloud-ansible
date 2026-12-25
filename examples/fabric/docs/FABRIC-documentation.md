# FABRIC

## Table of Contents

- [Fabric Switches and Management IP](#fabric-switches-and-management-ip)
  - [Fabric Switches with inband Management IP](#fabric-switches-with-inband-management-ip)
- [Fabric Topology](#fabric-topology)
- [Fabric IP Allocation](#fabric-ip-allocation)
  - [Fabric Point-To-Point Links](#fabric-point-to-point-links)
  - [Point-To-Point Links Node Allocation](#point-to-point-links-node-allocation)
  - [Loopback Interfaces (BGP EVPN Peering)](#loopback-interfaces-bgp-evpn-peering)
  - [Loopback0 Interfaces Node Allocation](#loopback0-interfaces-node-allocation)
  - [VTEP Loopback VXLAN Tunnel Source Interfaces (VTEPs Only)](#vtep-loopback-vxlan-tunnel-source-interfaces-vteps-only)
  - [VTEP Loopback Node allocation](#vtep-loopback-node-allocation)

## Fabric Switches and Management IP

| POD | Type | Node | Management IP | Platform | Provisioned in CloudVision | Serial Number |
| --- | ---- | ---- | ------------- | -------- | -------------------------- | ------------- |
| FABRIC | l3leaf | leaf1a | 192.0.2.111/24 | 7050X3 | Provisioned | - |
| FABRIC | l3leaf | leaf1b | 192.0.2.112/24 | 7050X3 | Provisioned | - |
| FABRIC | spine | spine1 | 192.0.2.101/24 | 7050X3 | Provisioned | - |
| FABRIC | spine | spine2 | 192.0.2.102/24 | 7050X3 | Provisioned | - |

> Provision status is based on Ansible inventory declaration and do not represent real status from CloudVision.

### Fabric Switches with inband Management IP

| POD | Type | Node | Management IP | Inband Interface |
| --- | ---- | ---- | ------------- | ---------------- |

## Fabric Topology

| Type | Node | Node Interface | Peer Type | Peer Node | Peer Interface |
| ---- | ---- | -------------- | --------- | --------- | -------------- |
| l3leaf | leaf1a | Ethernet49/1 | spine | spine1 | Ethernet1/1 |
| l3leaf | leaf1a | Ethernet50/1 | spine | spine2 | Ethernet1/1 |
| l3leaf | leaf1a | Ethernet53/1 | mlag_peer | leaf1b | Ethernet53/1 |
| l3leaf | leaf1a | Ethernet54/1 | mlag_peer | leaf1b | Ethernet54/1 |
| l3leaf | leaf1b | Ethernet49/1 | spine | spine1 | Ethernet2/1 |
| l3leaf | leaf1b | Ethernet50/1 | spine | spine2 | Ethernet2/1 |

## Fabric IP Allocation

### Fabric Point-To-Point Links

| Uplink IPv4 Pool | Available Addresses | Assigned addresses | Assigned Address % |
| ---------------- | ------------------- | ------------------ | ------------------ |
| 10.255.255.0/26 | 64 | 8 | 12.5 % |

### Point-To-Point Links Node Allocation

| Node | Node Interface | Node IP Address | Peer Node | Peer Interface | Peer IP Address |
| ---- | -------------- | --------------- | --------- | -------------- | --------------- |
| leaf1a | Ethernet49/1 | 10.255.255.1/31 | spine1 | Ethernet1/1 | 10.255.255.0/31 |
| leaf1a | Ethernet50/1 | 10.255.255.3/31 | spine2 | Ethernet1/1 | 10.255.255.2/31 |
| leaf1b | Ethernet49/1 | 10.255.255.5/31 | spine1 | Ethernet2/1 | 10.255.255.4/31 |
| leaf1b | Ethernet50/1 | 10.255.255.7/31 | spine2 | Ethernet2/1 | 10.255.255.6/31 |

### Loopback Interfaces (BGP EVPN Peering)

| Loopback Pool | Available Addresses | Assigned addresses | Assigned Address % |
| ------------- | ------------------- | ------------------ | ------------------ |
| 10.255.0.0/27 | 32 | 2 | 6.25 % |
| 10.255.0.32/27 | 32 | 2 | 6.25 % |

### Loopback0 Interfaces Node Allocation

| POD | Node | Loopback0 |
| --- | ---- | --------- |
| FABRIC | leaf1a | 10.255.0.35/32 |
| FABRIC | leaf1b | 10.255.0.36/32 |
| FABRIC | spine1 | 10.255.0.1/32 |
| FABRIC | spine2 | 10.255.0.2/32 |

### VTEP Loopback VXLAN Tunnel Source Interfaces (VTEPs Only)

| VTEP Loopback Pool | Available Addresses | Assigned addresses | Assigned Address % |
| ------------------ | ------------------- | ------------------ | ------------------ |
| 10.255.1.0/27 | 32 | 2 | 6.25 % |

### VTEP Loopback Node allocation

| POD | Node | Loopback1 |
| --- | ---- | --------- |
| FABRIC | leaf1a | 10.255.1.3/32 |
| FABRIC | leaf1b | 10.255.1.3/32 |
