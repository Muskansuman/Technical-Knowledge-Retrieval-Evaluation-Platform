# NetEdge R500 Gateway Redundancy with VRRP

## Configuring VRRP

Two routers share a virtual gateway address; hosts use it as their default gateway. Configure 'vrrp.group.<id>.virtual_ip' and a priority on each router; the higher priority becomes master and answers for the virtual MAC address.

## Both Routers Become Master

If the routers stop hearing each other's advertisements, both declare themselves master and answer for the same address, causing intermittent reachability. Check that the VLAN between them carries multicast 224.0.0.18, that the group IDs and authentication match, and that no ACL blocks protocol 112.

## Interface Tracking and Preemption

Track the uplink so the master lowers its priority when its WAN link fails and the backup takes over. Enable preemption so the preferred router takes the role back after recovery, with a delay to let routing converge first.
