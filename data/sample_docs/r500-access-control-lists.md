# NetEdge R500 Access Control Lists

## Rule Order and the Implicit Deny

Rules are evaluated from top to bottom and the first match wins, so put specific rules before general ones. Every list ends with an invisible deny-all, so traffic not explicitly permitted is dropped.

## ACLs Blocking Routing Protocols

An interface ACL that permits only user traffic also drops OSPF (IP protocol 89), BGP (TCP 179) and VRRP (protocol 112), so adjacencies fail right after the ACL is applied. Add explicit permits for control plane traffic at the top of the list.

## Logging Rule Hits

Add 'log' to a rule to record matches, and use 'show acl <name> counters' to see which rules are being hit. Avoid logging high-volume permit rules because logging is handled by the CPU.
