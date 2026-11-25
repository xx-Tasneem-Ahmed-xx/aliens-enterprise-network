# -*- coding: utf-8 -*-
"""
netdata.py - single source of truth for the CMPS301 Engineering Corporation network.
Everything (device configs, documentation tables, test matrix, evidence command lists)
is generated from the data below so the files can never disagree with each other.
"""

# ---------------------------------------------------------------- VLANs
VLANS = [  # id, name, network, gateway
    (10, "ADMIN",           "192.168.10.0/24", "192.168.10.1"),
    (20, "ENGINEERING",     "192.168.20.0/24", "192.168.20.1"),
    (30, "IT",              "192.168.30.0/24", "192.168.30.1"),
    (50, "SERVERS",         "192.168.50.0/24", "192.168.50.1"),
    (60, "BRANCH-STAFF",    "192.168.60.0/24", "192.168.60.1"),
    (70, "BRANCH-STUDENTS", "192.168.70.0/24", "192.168.70.1"),
]
VLAN_NAME = {v[0]: v[1] for v in VLANS}

# ---------------------------------------------------------------- switches
# access: (port, vlan, connected device) ; trunks: (port, neighbour)
SWITCHES = {
    "SW-HQ1": dict(vlans=[10, 20, 30, 50],
                   access=[("Fa0/1", 10, "HQ-PC1"), ("Fa0/2", 10, "HQ-PC2"),
                           ("Fa0/3", 20, "HQ-PC3"), ("Fa0/4", 30, "HQ-PC4"),
                           ("Fa0/5", 10, "ADMIN-WEB")],
                   trunks=[("G0/1", "R-HQ1 G0/0"), ("G0/2", "SW-HQ2 G0/1")]),
    "SW-HQ2": dict(vlans=[10, 20, 30, 50],
                   access=[("Fa0/1", 20, "HQ-PC5"), ("Fa0/2", 30, "HQ-PC6"),
                           ("Fa0/3", 30, "HQ-PC7"), ("Fa0/4", 50, "DNS-WEB")],
                   trunks=[("G0/1", "SW-HQ1 G0/2")]),
    "SW-BR1": dict(vlans=[60, 70],
                   access=[("Fa0/1", 60, "BR-PC1"), ("Fa0/2", 60, "BR-PC2")],
                   trunks=[("G0/1", "R-BR1 G0/0"), ("G0/2", "SW-BR2 G0/1")]),
    "SW-BR2": dict(vlans=[60, 70],
                   access=[("Fa0/1", 70, "BR-PC3"), ("Fa0/2", 70, "BR-PC4")],
                   trunks=[("G0/1", "SW-BR1 G0/2")]),
}


def long_if(short):
    return short.replace("Fa", "FastEthernet").replace("G", "GigabitEthernet")


def switch_config(name):
    s = SWITCHES[name]
    out = ["enable", "configure terminal", "hostname " + name, "no ip domain-lookup"]
    for v in s["vlans"]:
        out += ["vlan %d" % v, " name %s" % VLAN_NAME[v]]
    out.append("exit")
    for port, vlan, dev in s["access"]:
        out += ["interface " + long_if(port),
                " description %s (VLAN %d %s)" % (dev, vlan, VLAN_NAME[vlan]),
                " switchport mode access",
                " switchport access vlan %d" % vlan,
                " spanning-tree portfast",
                "exit"]
    for port, nb in s["trunks"]:
        out += ["interface " + long_if(port),
                " description Trunk to " + nb,
                " switchport mode trunk",
                "exit"]
    out += ["end", "write memory"]
    return "\n".join(out) + "\n"


# ---------------------------------------------------------------- routers
R_ISP = """enable
configure terminal
hostname R-ISP
no ip domain-lookup
interface GigabitEthernet0/0
 description Link to R-HQ2
 ip address 203.0.113.1 255.255.255.252
 no shutdown
exit
interface GigabitEthernet0/1
 description Link to INTERNET-SERVER
 ip address 198.51.100.1 255.255.255.0
 no shutdown
exit
end
write memory
"""

R_HQ2 = """enable
configure terminal
hostname R-HQ2
no ip domain-lookup
interface GigabitEthernet0/0
 description Link to R-HQ1
 ip address 10.0.0.6 255.255.255.252
 ip nat inside
 no shutdown
exit
interface GigabitEthernet0/1
 description Link to R-BR1
 ip address 10.0.0.1 255.255.255.252
 ip nat inside
 no shutdown
exit
interface GigabitEthernet0/2
 description Link to R-ISP (Internet)
 ip address 203.0.113.2 255.255.255.252
 ip nat outside
 no shutdown
exit
router ospf 1
 router-id 2.2.2.2
 network 10.0.0.4 0.0.0.3 area 0
 network 10.0.0.0 0.0.0.3 area 0
 default-information originate
exit
ip route 0.0.0.0 0.0.0.0 203.0.113.1
access-list 1 permit 192.168.10.0 0.0.0.255
access-list 1 permit 192.168.20.0 0.0.0.255
access-list 1 permit 192.168.30.0 0.0.0.255
access-list 1 permit 192.168.50.0 0.0.0.255
access-list 1 permit 192.168.60.0 0.0.0.255
access-list 1 permit 192.168.70.0 0.0.0.255
ip nat inside source list 1 interface GigabitEthernet0/2 overload
end
write memory
"""

R_HQ1 = """enable
configure terminal
hostname R-HQ1
no ip domain-lookup
ip access-list extended ENG-IN
 deny tcp 192.168.20.0 0.0.0.255 192.168.10.0 0.0.0.255 eq 80
 permit ip any any
exit
interface GigabitEthernet0/0
 description Trunk to SW-HQ1 (router-on-a-stick)
 no ip address
 no shutdown
exit
interface GigabitEthernet0/0.10
 description ADMIN gateway
 encapsulation dot1Q 10
 ip address 192.168.10.1 255.255.255.0
exit
interface GigabitEthernet0/0.20
 description ENGINEERING gateway
 encapsulation dot1Q 20
 ip address 192.168.20.1 255.255.255.0
 ip access-group ENG-IN in
exit
interface GigabitEthernet0/0.30
 description IT gateway
 encapsulation dot1Q 30
 ip address 192.168.30.1 255.255.255.0
exit
interface GigabitEthernet0/0.50
 description SERVERS gateway
 encapsulation dot1Q 50
 ip address 192.168.50.1 255.255.255.0
exit
interface GigabitEthernet0/1
 description Link to R-HQ2
 ip address 10.0.0.5 255.255.255.252
 no shutdown
exit
ip dhcp excluded-address 192.168.10.1 192.168.10.20
ip dhcp excluded-address 192.168.20.1 192.168.20.20
ip dhcp excluded-address 192.168.30.1 192.168.30.20
ip dhcp pool HQ-ADMIN
 network 192.168.10.0 255.255.255.0
 default-router 192.168.10.1
 dns-server 192.168.50.10
exit
ip dhcp pool HQ-ENGINEERING
 network 192.168.20.0 255.255.255.0
 default-router 192.168.20.1
 dns-server 192.168.50.10
exit
ip dhcp pool HQ-IT
 network 192.168.30.0 255.255.255.0
 default-router 192.168.30.1
 dns-server 192.168.50.10
exit
router ospf 1
 router-id 1.1.1.1
 passive-interface default
 no passive-interface GigabitEthernet0/1
 network 192.168.10.0 0.0.0.255 area 0
 network 192.168.20.0 0.0.0.255 area 0
 network 192.168.30.0 0.0.0.255 area 0
 network 192.168.50.0 0.0.0.255 area 0
 network 10.0.0.4 0.0.0.3 area 0
exit
end
write memory
"""

R_BR1 = """enable
configure terminal
hostname R-BR1
no ip domain-lookup
ip access-list extended BRANCH-STUDENTS-IN
 deny ip 192.168.70.0 0.0.0.255 192.168.10.0 0.0.0.255
 permit tcp 192.168.70.0 0.0.0.255 host 192.168.50.10 eq 80
 permit udp 192.168.70.0 0.0.0.255 host 192.168.50.10 eq 53
 permit tcp 192.168.70.0 0.0.0.255 host 192.168.50.10 eq 53
 permit ip any any
exit
interface GigabitEthernet0/0
 description Trunk to SW-BR1 (router-on-a-stick)
 no ip address
 no shutdown
exit
interface GigabitEthernet0/0.60
 description BRANCH-STAFF gateway
 encapsulation dot1Q 60
 ip address 192.168.60.1 255.255.255.0
exit
interface GigabitEthernet0/0.70
 description BRANCH-STUDENTS gateway
 encapsulation dot1Q 70
 ip address 192.168.70.1 255.255.255.0
 ip access-group BRANCH-STUDENTS-IN in
exit
interface GigabitEthernet0/1
 description Link to R-HQ2
 ip address 10.0.0.2 255.255.255.252
 no shutdown
exit
ip dhcp excluded-address 192.168.60.1 192.168.60.20
ip dhcp excluded-address 192.168.70.1 192.168.70.20
ip dhcp pool BRANCH-STAFF
 network 192.168.60.0 255.255.255.0
 default-router 192.168.60.1
 dns-server 192.168.50.10
exit
ip dhcp pool BRANCH-STUDENTS
 network 192.168.70.0 255.255.255.0
 default-router 192.168.70.1
 dns-server 192.168.50.10
exit
router ospf 1
 router-id 3.3.3.3
 passive-interface default
 no passive-interface GigabitEthernet0/1
 network 192.168.60.0 0.0.0.255 area 0
 network 192.168.70.0 0.0.0.255 area 0
 network 10.0.0.0 0.0.0.3 area 0
exit
end
write memory
"""

ROUTER_CONFIGS = {"R-ISP": R_ISP, "R-HQ2": R_HQ2, "R-HQ1": R_HQ1, "R-BR1": R_BR1}


def device_config(name):
    if name in ROUTER_CONFIGS:
        return ROUTER_CONFIGS[name]
    return switch_config(name)


ALL_NETWORK_DEVICES = ["R-ISP", "R-HQ2", "R-HQ1", "R-BR1", "SW-HQ1", "SW-HQ2", "SW-BR1", "SW-BR2"]

# ---------------------------------------------------------------- physical links
LINKS = [  # A, ifA, B, ifB, network / note
    ("R-HQ1", "G0/0", "SW-HQ1", "G0/1", "Trunk (VLAN 10,20,30,50)"),
    ("HQ-PC1", "Fa0", "SW-HQ1", "Fa0/1", "VLAN 10"),
    ("HQ-PC2", "Fa0", "SW-HQ1", "Fa0/2", "VLAN 10"),
    ("HQ-PC3", "Fa0", "SW-HQ1", "Fa0/3", "VLAN 20"),
    ("HQ-PC4", "Fa0", "SW-HQ1", "Fa0/4", "VLAN 30"),
    ("ADMIN-WEB", "Fa0", "SW-HQ1", "Fa0/5", "VLAN 10"),
    ("SW-HQ1", "G0/2", "SW-HQ2", "G0/1", "Trunk"),
    ("HQ-PC5", "Fa0", "SW-HQ2", "Fa0/1", "VLAN 20"),
    ("HQ-PC6", "Fa0", "SW-HQ2", "Fa0/2", "VLAN 30"),
    ("HQ-PC7", "Fa0", "SW-HQ2", "Fa0/3", "VLAN 30"),
    ("DNS-WEB", "Fa0", "SW-HQ2", "Fa0/4", "VLAN 50"),
    ("R-BR1", "G0/0", "SW-BR1", "G0/1", "Trunk (VLAN 60,70)"),
    ("BR-PC1", "Fa0", "SW-BR1", "Fa0/1", "VLAN 60"),
    ("BR-PC2", "Fa0", "SW-BR1", "Fa0/2", "VLAN 60"),
    ("SW-BR1", "G0/2", "SW-BR2", "G0/1", "Trunk"),
    ("BR-PC3", "Fa0", "SW-BR2", "Fa0/1", "VLAN 70"),
    ("BR-PC4", "Fa0", "SW-BR2", "Fa0/2", "VLAN 70"),
    ("R-HQ1", "G0/1", "R-HQ2", "G0/0", "10.0.0.4/30"),
    ("R-HQ2", "G0/1", "R-BR1", "G0/1", "10.0.0.0/30"),
    ("R-HQ2", "G0/2", "R-ISP", "G0/0", "203.0.113.0/30"),
    ("R-ISP", "G0/1", "INTERNET-SERVER", "Fa0", "198.51.100.0/24"),
]

# ---------------------------------------------------------------- PCs / servers
PCS = [  # name, switch, port, vlan, pool
    ("HQ-PC1", "SW-HQ1", "Fa0/1", 10, "HQ-ADMIN"),
    ("HQ-PC2", "SW-HQ1", "Fa0/2", 10, "HQ-ADMIN"),
    ("HQ-PC3", "SW-HQ1", "Fa0/3", 20, "HQ-ENGINEERING"),
    ("HQ-PC4", "SW-HQ1", "Fa0/4", 30, "HQ-IT"),
    ("HQ-PC5", "SW-HQ2", "Fa0/1", 20, "HQ-ENGINEERING"),
    ("HQ-PC6", "SW-HQ2", "Fa0/2", 30, "HQ-IT"),
    ("HQ-PC7", "SW-HQ2", "Fa0/3", 30, "HQ-IT"),
    ("BR-PC1", "SW-BR1", "Fa0/1", 60, "BRANCH-STAFF"),
    ("BR-PC2", "SW-BR1", "Fa0/2", 60, "BRANCH-STAFF"),
    ("BR-PC3", "SW-BR2", "Fa0/1", 70, "BRANCH-STUDENTS"),
    ("BR-PC4", "SW-BR2", "Fa0/2", 70, "BRANCH-STUDENTS"),
]

# The router hands out the lowest free address (.21 first, because .1-.20 are excluded).
# These are the leases you get IF you switch the PCs to DHCP in the order of the PCS list.
# ALWAYS confirm with `ipconfig` / `show ip dhcp binding` and edit config.json if different.
EXPECTED_LEASES = {
    "HQ-PC1": "192.168.10.21", "HQ-PC2": "192.168.10.22",
    "HQ-PC3": "192.168.20.21", "HQ-PC5": "192.168.20.22",
    "HQ-PC4": "192.168.30.21", "HQ-PC6": "192.168.30.22", "HQ-PC7": "192.168.30.23",
    "BR-PC1": "192.168.60.21", "BR-PC2": "192.168.60.22",
    "BR-PC3": "192.168.70.21", "BR-PC4": "192.168.70.22",
}

SERVERS = [  # name, ip, mask, gw, dns, services
    ("DNS-WEB", "192.168.50.10", "255.255.255.0", "192.168.50.1", "192.168.50.10", "DNS, HTTP"),
    ("ADMIN-WEB", "192.168.10.10", "255.255.255.0", "192.168.10.1", "192.168.50.10", "HTTP"),
    ("INTERNET-SERVER", "198.51.100.10", "255.255.255.0", "198.51.100.1", "-", "HTTP"),
]

DNS_RECORDS = [("www.cmps301.local", "192.168.50.10"),
               ("dns.cmps301.local", "192.168.50.10"),
               ("www.admin.local", "192.168.10.10")]

HTML_INTERNAL = "<html><body>CMPS301 Engineering Corporation<br>Internal Network Web Portal</body></html>"
HTML_EXTERNAL = "<html><body>CMPS301 External Internet Server</body></html>"

DEVICE_LIST = [  # name, type, model, role
    ("R-HQ1", "Router", "Cisco 2911", "HQ inter-VLAN routing (router-on-a-stick), DHCP for VLAN 10/20/30, OSPF, ACL ENG-IN"),
    ("R-HQ2", "Router", "Cisco 2911", "Enterprise WAN / Internet edge: OSPF hub, default route, NAT/PAT"),
    ("R-BR1", "Router", "Cisco 2911", "Branch inter-VLAN routing, DHCP for VLAN 60/70, OSPF, ACL BRANCH-STUDENTS-IN"),
    ("R-ISP", "Router", "Cisco 2911", "External Internet provider (not in OSPF)"),
    ("SW-HQ1", "Switch", "Cisco 2960", "HQ access/distribution switch (VLAN 10,20,30,50)"),
    ("SW-HQ2", "Switch", "Cisco 2960", "HQ access switch (VLAN 10,20,30,50)"),
    ("SW-BR1", "Switch", "Cisco 2960", "Branch switch (VLAN 60,70)"),
    ("SW-BR2", "Switch", "Cisco 2960", "Branch access switch (VLAN 60,70)"),
] + [(p[0], "PC", "PC-PT", "DHCP client, VLAN %d (%s)" % (p[3], VLAN_NAME[p[3]])) for p in PCS] + [
    ("DNS-WEB", "Server", "Server-PT", "Internal DNS + HTTP server (VLAN 50)"),
    ("ADMIN-WEB", "Server", "Server-PT", "Admin HTTP server (VLAN 10)"),
    ("INTERNET-SERVER", "Server", "Server-PT", "External HTTP server behind R-ISP"),
]

ROUTER_INTERFACES = [  # router, interface, ip/mask, encap/VLAN, connected to, features
    ("R-HQ1", "G0/0", "no IP (trunk)", "802.1Q trunk", "SW-HQ1 G0/1", "parent of sub-interfaces"),
    ("R-HQ1", "G0/0.10", "192.168.10.1/24", "dot1Q 10", "VLAN 10 ADMIN", "DHCP pool HQ-ADMIN"),
    ("R-HQ1", "G0/0.20", "192.168.20.1/24", "dot1Q 20", "VLAN 20 ENGINEERING", "DHCP pool HQ-ENGINEERING; ACL ENG-IN in"),
    ("R-HQ1", "G0/0.30", "192.168.30.1/24", "dot1Q 30", "VLAN 30 IT", "DHCP pool HQ-IT"),
    ("R-HQ1", "G0/0.50", "192.168.50.1/24", "dot1Q 50", "VLAN 50 SERVERS", "static servers"),
    ("R-HQ1", "G0/1", "10.0.0.5/30", "routed", "R-HQ2 G0/0", "OSPF area 0"),
    ("R-HQ2", "G0/0", "10.0.0.6/30", "routed", "R-HQ1 G0/1", "OSPF area 0; NAT inside"),
    ("R-HQ2", "G0/1", "10.0.0.1/30", "routed", "R-BR1 G0/1", "OSPF area 0; NAT inside"),
    ("R-HQ2", "G0/2", "203.0.113.2/30", "routed", "R-ISP G0/0", "NAT outside; default route"),
    ("R-BR1", "G0/0", "no IP (trunk)", "802.1Q trunk", "SW-BR1 G0/1", "parent of sub-interfaces"),
    ("R-BR1", "G0/0.60", "192.168.60.1/24", "dot1Q 60", "VLAN 60 BRANCH-STAFF", "DHCP pool BRANCH-STAFF"),
    ("R-BR1", "G0/0.70", "192.168.70.1/24", "dot1Q 70", "VLAN 70 BRANCH-STUDENTS", "DHCP pool BRANCH-STUDENTS; ACL BRANCH-STUDENTS-IN in"),
    ("R-BR1", "G0/1", "10.0.0.2/30", "routed", "R-HQ2 G0/1", "OSPF area 0"),
    ("R-ISP", "G0/0", "203.0.113.1/30", "routed", "R-HQ2 G0/2", "no OSPF"),
    ("R-ISP", "G0/1", "198.51.100.1/24", "routed", "INTERNET-SERVER Fa0", "no OSPF"),
]

# ---------------------------------------------------------------- connectivity matrix
# id, source group, destination group, expected, source PC, dest (device name or literal), method
TESTS = [
    (1, "ADMIN", "ENGINEERING", "PASS", "HQ-PC1", "HQ-PC3", "ping"),
    (2, "ADMIN", "IT", "PASS", "HQ-PC1", "HQ-PC4", "ping"),
    (3, "ADMIN", "SERVER", "PASS", "HQ-PC1", "192.168.50.10", "ping"),
    (4, "ENGINEERING", "ADMIN", "PASS", "HQ-PC3", "HQ-PC1", "ping"),
    (5, "ENGINEERING", "IT", "PASS", "HQ-PC3", "HQ-PC4", "ping"),
    (6, "ENGINEERING", "SERVER", "PASS", "HQ-PC3", "192.168.50.10", "ping"),
    (7, "IT", "ADMIN", "PASS", "HQ-PC4", "HQ-PC1", "ping"),
    (8, "IT", "ENGINEERING", "PASS", "HQ-PC4", "HQ-PC3", "ping"),
    (9, "IT", "SERVER", "PASS", "HQ-PC4", "192.168.50.10", "ping"),
    (10, "BRANCH-STAFF", "ADMIN", "PASS", "BR-PC1", "HQ-PC1", "ping"),
    (11, "BRANCH-STAFF", "SERVER", "PASS", "BR-PC1", "192.168.50.10", "ping"),
    (12, "BRANCH-STUDENTS", "ADMIN", "FAIL", "BR-PC3", "HQ-PC1", "ping"),
    (13, "BRANCH-STUDENTS", "SERVER", "PASS", "BR-PC3", "192.168.50.10", "ping + http://192.168.50.10"),
    (14, "BRANCH-STUDENTS", "DNS", "PASS", "BR-PC3", "www.cmps301.local", "web browser http://www.cmps301.local"),
    (15, "BRANCH-STUDENTS", "INTERNET-SERVER", "PASS", "BR-PC3", "198.51.100.10", "web browser http://198.51.100.10"),
    (16, "ENGINEERING", "ADMIN using HTTP", "FAIL", "HQ-PC3", "192.168.10.10", "web browser http://192.168.10.10"),
]

# ---------------------------------------------------------------- troubleshooting catalogue
FAULTS = [
    (1, "Wrong access VLAN on a PC port",
     "On SW-HQ1: interface Fa0/3, switchport access vlan 30",
     "HQ-PC3 (Engineering) gets a 192.168.30.x address after renewing DHCP; Engineering tests/ACL no longer apply",
     "ipconfig on the PC; show vlan brief and show interfaces status on SW-HQ1",
     "interface FastEthernet0/3 / switchport access vlan 20, then renew DHCP on the PC"),
    (2, "Trunk port set to access mode",
     "On SW-HQ1: interface G0/1, switchport mode access",
     "No HQ PC gets DHCP (169.254.x.x) and nothing is reachable from HQ",
     "show interfaces trunk on SW-HQ1 (G0/1 missing); show ip interface brief on R-HQ1",
     "interface GigabitEthernet0/1 / switchport mode trunk"),
    (3, "Wrong 802.1Q ID on a sub-interface",
     "On R-HQ1: interface G0/0.30, encapsulation dot1Q 40",
     "VLAN 30 (IT) hosts cannot reach their gateway and get no DHCP",
     "show running-config interface g0/0.30 on R-HQ1; compare with show vlan brief",
     "interface GigabitEthernet0/0.30 / encapsulation dot1Q 30"),
    (4, "OSPF neighbour missing (passive / network statement)",
     "On R-BR1: router ospf 1 / passive-interface GigabitEthernet0/1",
     "Branch LANs missing from HQ routing tables and vice versa; show ip ospf neighbor empty on R-BR1",
     "show ip ospf neighbor, show ip protocols, show ip route on R-BR1 and R-HQ2",
     "router ospf 1 / no passive-interface GigabitEthernet0/1"),
    (5, "Default route missing on the edge router",
     "On R-HQ2: no ip route 0.0.0.0 0.0.0.0 203.0.113.1",
     "Internet server unreachable from every PC; internal routers lose the O*E2 default route",
     "show ip route on R-HQ2 and R-HQ1 (no 0.0.0.0/0)",
     "ip route 0.0.0.0 0.0.0.0 203.0.113.1 (OSPF default-information originate re-advertises it)"),
    (6, "NAT inside/outside swapped",
     "On R-HQ2: interface G0/2 / ip nat inside",
     "Internal PCs ping the Internet server but get no reply; show ip nat translations is empty",
     "show ip nat statistics, show running-config on R-HQ2",
     "interface G0/2 / ip nat outside (G0/0 and G0/1 stay ip nat inside)"),
    (7, "ACL line order / direction wrong",
     "On R-BR1: add permit ip any any before the deny line (or apply the ACL with 'out')",
     "BR-PC3 (Students) can reach the Admin network",
     "show access-lists (no hits on the deny line), show running-config interface g0/0.70",
     "Remove and recreate the ACL with the deny line first; apply with ip access-group BRANCH-STUDENTS-IN in"),
    (8, "DHCP pool missing the DNS server / reserved range",
     "On R-HQ1: no dns-server in pool HQ-IT or remove the excluded-address range",
     "PCs resolve no names, or receive addresses from .1 (the gateway address)",
     "ipconfig /all on the PC, show ip dhcp pool, show running-config on R-HQ1",
     "dns-server 192.168.50.10 inside the pool; ip dhcp excluded-address 192.168.30.1 192.168.30.20"),
]

# ---------------------------------------------------------------- evidence commands
ROUTER_CMDS = ["show ip interface brief", "show ip route", "show ip ospf neighbor",
               "show ip protocols", "show ip dhcp binding", "show access-lists",
               "show running-config"]
HQ2_CMDS = ["show ip interface brief", "show ip route", "show ip ospf neighbor",
            "show ip protocols", "show ip dhcp binding", "show access-lists",
            "show ip nat translations", "show ip nat statistics", "show running-config"]
SWITCH_CMDS = ["show vlan brief", "show interfaces trunk", "show mac address-table",
               "show interfaces status", "show running-config"]


def evidence_cmds(dev):
    if dev == "R-HQ2":
        return HQ2_CMDS
    if dev.startswith("R-"):
        return ROUTER_CMDS
    return SWITCH_CMDS


EVIDENCE_ORDER = ["R-HQ1", "R-HQ2", "R-BR1", "R-ISP", "SW-HQ1", "SW-HQ2", "SW-BR1", "SW-BR2"]
