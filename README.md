# Aliens Enterprise Network

A two-site enterprise network design for **HQ** and a **Branch**. The project demonstrates VLAN segmentation, router-on-a-stick inter-VLAN routing, OSPF, DHCP, DNS, HTTP services, NAT/PAT, and extended ACLs in Cisco Packet Tracer.

The network gives both sites shared internal connectivity and a single internet exit through the HQ core router. Department traffic is separated into VLANs, addresses are assigned automatically to user PCs, and selected traffic is blocked by policy.

## Project goals

The network is designed to:

- Separate Admin, Engineering, IT, Servers, Branch Staff, and Branch Students into different VLANs.
- Route traffic between departments and between the two sites when permitted.
- Provide DHCP configuration automatically to user PCs.
- Resolve internal names and serve internal web pages.
- Let all internal networks share one public IP through NAT/PAT.
- Prevent Branch Students from reaching Admin networks.
- Prevent Engineering users from opening Admin web pages over HTTP.

## Topology

![Aliens Enterprise Network diagram](./tools/diagram.png)

### Router links

| Link | Network | Endpoints |
|---|---|---|
| Branch to core | `10.0.0.0/30` | R-BR1 G0/1 â€” `10.0.0.2`; R-HQ2 G0/1 â€” `10.0.0.1` |
| HQ to core | `10.0.0.4/30` | R-HQ1 G0/1 â€” `10.0.0.5`; R-HQ2 G0/0 â€” `10.0.0.6` |
| Core to ISP | `203.0.113.0/30` | R-HQ2 G0/2 â€” `203.0.113.2`; R-ISP G0/0 â€” `203.0.113.1` |
| ISP to internet server | `198.51.100.0/24` | R-ISP G0/1 â€” `198.51.100.1`; INTERNET-SERVER â€” `198.51.100.10` |

## VLAN and IP plan

The project uses the same addressing pattern throughout the internal network:

- The VLAN number matches the third octet of the subnet.
- The default gateway is always `.1`.
- Static servers use `.10` where applicable.
- DHCP clients begin at `.21` because `.1` through `.20` are excluded.

| VLAN | Name | Network | Gateway | Main devices |
|---:|---|---|---|---|
| 10 | ADMIN | `192.168.10.0/24` | `192.168.10.1` | HQ-PC1, HQ-PC2, ADMIN-WEB |
| 20 | ENGINEERING | `192.168.20.0/24` | `192.168.20.1` | HQ-PC3, HQ-PC5 |
| 30 | IT | `192.168.30.0/24` | `192.168.30.1` | HQ-PC4, HQ-PC6, HQ-PC7 |
| 50 | SERVERS | `192.168.50.0/24` | `192.168.50.1` | DNS-WEB |
| 60 | BRANCH-STAFF | `192.168.60.0/24` | `192.168.60.1` | BR-PC1, BR-PC2 |
| 70 | BRANCH-STUDENTS | `192.168.70.0/24` | `192.168.70.1` | BR-PC3, BR-PC4 |

Each site has two switches connected by a trunk. Router-facing links use 802.1Q trunks so one physical router interface can carry several VLANs. User-facing ports are access ports assigned to one VLAN.

## Devices and services

| Device | Address | Role |
|---|---|---|
| R-HQ1 | Router ID `1.1.1.1` | HQ VLAN gateways and DHCP for HQ user VLANs |
| R-HQ2 | Router ID `2.2.2.2` | OSPF core, default route, and NAT/PAT edge |
| R-BR1 | Router ID `3.3.3.3` | Branch VLAN gateways and DHCP for Branch VLANs |
| R-ISP | No OSPF | Simulated external provider router |
| DNS-WEB | `192.168.50.10` | Internal DNS and company portal over HTTP |
| ADMIN-WEB | `192.168.10.10` | Admin web page used to test the Engineering HTTP block |
| INTERNET-SERVER | `198.51.100.10` | Simulated public website used to test NAT/PAT |

### Internal DNS records

| Name | Address |
|---|---|
| `www.cmps301.local` | `192.168.50.10` |
| `dns.cmps301.local` | `192.168.50.10` |
| `www.admin.local` | `192.168.10.10` |

## Routing

### Router-on-a-stick

R-HQ1 provides gateways for VLANs 10, 20, 30, and 50 through subinterfaces on G0/0. R-BR1 provides gateways for VLANs 60 and 70 through subinterfaces on G0/0.

A typical subinterface has this structure:

```text
interface GigabitEthernet0/0.20
 encapsulation dot1Q 20
 ip address 192.168.20.1 255.255.255.0
 ip access-group ENG-IN in
```

The physical interface carries no IP address. The subinterface supplies the gateway for its VLAN.

### OSPF

R-HQ1, R-HQ2, and R-BR1 run OSPF process 1 in area 0. R-ISP does not run OSPF because it represents an external provider.

- R-HQ1 advertises the HQ VLAN networks and the HQ-to-core link.
- R-BR1 advertises the Branch VLAN networks and the Branch-to-core link.
- R-HQ2 advertises the two internal router links and originates the default route.
- LAN-facing OSPF interfaces are passive. OSPF hellos are exchanged only across router-to-router links.
- R-HQ2 uses a static default route through R-ISP: `0.0.0.0/0 via 203.0.113.1`.
- R-HQ1 and R-BR1 learn the default route from OSPF as an external type 2 route.

Useful routing checks:

```text
show ip ospf neighbor
show ip route
show ip ospf interface brief
```

All expected OSPF neighbors should be in the `FULL` state. Remote internal LANs should appear as OSPF routes, and R-HQ1 and R-BR1 should have an OSPF-learned default route.

## DHCP

R-HQ1 provides DHCP for the HQ user VLANs. R-BR1 provides DHCP for the Branch Staff and Branch Students VLANs. VLAN 50 does not use DHCP because its servers have static addresses.

The pools provide each PC with:

- An IP address and subnet mask.
- The correct VLAN gateway.
- DNS server `192.168.50.10`.

The address range from `.1` through `.20` is excluded so that gateways and static devices are not assigned to clients.

Check leases with:

```text
show ip dhcp binding
```

On a Packet Tracer PC, use `ipconfig` and renew the address if necessary.

## NAT/PAT

R-HQ2 provides the only internet exit. Internal private addresses are translated to the public address `203.0.113.2` on G0/2.

- G0/0 and G0/1 are marked as NAT inside interfaces.
- G0/2 is marked as the NAT outside interface.
- A standard access list identifies internal networks for translation.
- `overload` enables PAT, allowing many internal hosts to share one public IP by using different source ports.

Check translations and statistics with:

```text
show ip nat translations
show ip nat statistics
```

For example, a Branch Student connection may appear as:

```text
Inside local:   192.168.70.21:1028
Inside global:  203.0.113.2:1028
Destination:   198.51.100.10:80
```

Internal traffic between company VLANs is not translated. NAT occurs only when traffic exits through R-HQ2 toward R-ISP.

## Access-control policies

The ACLs are applied inbound on the source VLAN subinterface. They are read from top to bottom, and the first matching rule is used.

### `ENG-IN` on R-HQ1 G0/0.20

| Sequence | Rule | Result |
|---:|---|---|
| 10 | Deny TCP from `192.168.20.0/24` to `192.168.10.0/24` on port 80 | Engineering cannot open Admin HTTP pages |
| 20 | Permit IP any-to-any | Other Engineering traffic is allowed |

### `BRANCH-STUDENTS-IN` on R-BR1 G0/0.70

| Sequence | Rule | Result |
|---:|---|---|
| 10 | Deny IP from `192.168.70.0/24` to `192.168.10.0/24` | Students cannot reach Admin |
| 20 | Permit TCP to `192.168.50.10` on port 80 | Students can open the internal portal |
| 30 | Permit UDP to `192.168.50.10` on port 53 | Students can use normal DNS lookups |
| 40 | Permit TCP to `192.168.50.10` on port 53 | Students can use DNS over TCP for large replies |
| 50 | Permit IP any-to-any | Other traffic, including internet access, is allowed |

The final permit rules are intentional. Without them, the implicit deny at the end of every ACL would also block allowed traffic such as DHCP, DNS, and internet access.

Check ACL hit counters with:

```text
show access-lists
```

## Expected behavior

The projectâ€™s 16 connectivity tests produced the following expected results:

| Test group | Expected result | Reason |
|---|---|---|
| HQ VLANs to one another and to the server | Pass | Router-on-a-stick and permit rules |
| Branch Staff to Admin and the server | Pass | No blocking ACL is applied to VLAN 60 |
| Branch Students to Admin | Fail | `BRANCH-STUDENTS-IN` sequence 10 denies the traffic |
| Branch Students to the server, DNS name, and internet | Pass | ACL permits, OSPF, default route, and PAT |
| Engineering opening `http://192.168.10.10` | Fail | `ENG-IN` sequence 10 denies TCP port 80 |

A failed test is expected when it verifies a security rule. In Packet Tracer Simulation mode, filter for DNS and HTTP to follow the Branch Student request across the switches, routers, ACL, and server.

## End-to-end traffic examples

### Branch Student browsing the simulated internet

1. BR-PC3 receives an address from the Branch Students DHCP pool.
2. The PC sends traffic for `198.51.100.10` to gateway `192.168.70.1`.
3. VLAN 70 is carried across the Branch switch trunks to R-BR1.
4. `BRANCH-STUDENTS-IN` permits the traffic through its final permit rule.
5. R-BR1 uses the OSPF-learned default route toward R-HQ2.
6. R-HQ2 uses its static default route toward R-ISP.
7. PAT changes the source to `203.0.113.2` and records the source port.
8. R-ISP delivers the request to `198.51.100.10`.
9. R-HQ2 translates the reply back to `192.168.70.21` and routes it to R-BR1.

If the same student requests `http://192.168.10.10`, R-BR1 drops the request at the student ACL.

### Branch Student resolving the internal portal name

The Branch PC receives DNS server `192.168.50.10` from DHCP. Its UDP DNS request travels from BR-PC3 through SW-BR2, SW-BR1, R-BR1, R-HQ2, R-HQ1, SW-HQ1, and SW-HQ2 to DNS-WEB. The request stays inside the company network, so NAT is not used.

DNS-WEB returns `www.cmps301.local = 192.168.50.10`. The browser then opens an HTTP connection to the same server using the same internal route in reverse.

Routers replace the Layer 2 MAC address at each hop. The IP addresses stay the same for this internal request. The VLAN tag changes when the traffic reaches the HQ switching path.

## Troubleshooting checklist

Use this order when a test fails:

1. **Check the PC address:** run `ipconfig` and confirm the PC received the expected subnet, gateway, and DNS server.
2. **Check VLAN membership:** use `show vlan brief` on the switch and confirm the access port is assigned to the intended VLAN.
3. **Check trunks:** use `show interfaces trunk` and confirm the router and switch-to-switch trunks are up and carrying the needed VLANs.
4. **Check interfaces:** use `show ip interface brief` and confirm interfaces are `up/up` with the expected addresses.
5. **Check OSPF:** use `show ip ospf neighbor` and confirm every expected neighbor is `FULL`.
6. **Check routes:** use `show ip route` and confirm remote VLAN routes and the default route are present.
7. **Check DHCP:** use `show ip dhcp binding` on R-HQ1 or R-BR1.
8. **Check ACL counters:** use `show access-lists` and confirm the expected permit or deny sequence is receiving hits.
9. **Check NAT:** use `show ip nat translations` and `show ip nat statistics` while a client accesses the internet server.
10. **Use Simulation mode:** filter for DNS and HTTP and step through the packet path.

## Design notes

- Router-on-a-stick is used because the 2960 switches do not perform Layer 3 routing. One trunk lets a router serve several VLAN gateways.
- `/30` networks are used for point-to-point router links because they provide two usable addresses.
- R-ISP is intentionally excluded from OSPF to represent an external provider.
- OSPF cost is one on each gigabit link. A route from R-BR1 to an HQ LAN through R-HQ2 and R-HQ1 therefore has a cost of three.
- ACLs are placed close to the source VLAN so unwanted traffic is dropped before it crosses the WAN.
