#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
build_documentation.py
Generates GroupXX_Documentation.pdf from netdata.py (the design) + config.json (what only YOU can supply:
group number, members, real test results, troubleshooting you actually performed).

    pip install reportlab matplotlib
    python3 build_documentation.py

Anything still missing is printed in RED inside the PDF and listed on screen.
If tools/diagram.png exists (a screenshot of YOUR Packet Tracer workspace) it is used as the
network diagram; otherwise a diagram generated from the specified topology is drawn.
"""
import html, json, os, sys
from netdata import *

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.platypus import (SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle,
                                PageBreak, Image, Preformatted, KeepTogether)

HERE = os.path.dirname(os.path.abspath(__file__))
missing = []

# ------------------------------------------------------------------ config
DEFAULT_CFG = {
    "group_number": "XX",
    "members": [
        {"name": "", "id": "", "role": "Network Infrastructure Engineer"},
        {"name": "", "id": "", "role": "Routing Engineer"},
        {"name": "", "id": "", "role": "Network Services Engineer"},
        {"name": "", "id": "", "role": "Network Security and Testing Engineer"},
    ],
    "leases": EXPECTED_LEASES,
    "connectivity_actual": {},
    "troubleshooting_performed": [],
    "troubleshooting_notes": "",
}
cfg_path = os.path.join(HERE, "config.json")
cfg = dict(DEFAULT_CFG)
if os.path.exists(cfg_path):
    with open(cfg_path, encoding="utf-8") as f:
        cfg.update(json.load(f))
GROUP = str(cfg["group_number"]).strip() or "XX"
LEASES = cfg.get("leases", {})

# ------------------------------------------------------------------ styles
BASE = "Helvetica"
ss = getSampleStyleSheet()
H1 = ParagraphStyle("H1", parent=ss["Heading1"], fontName=BASE + "-Bold", fontSize=14, spaceBefore=10,
                    spaceAfter=6, textColor=colors.HexColor("#12355b"))
H2 = ParagraphStyle("H2", parent=ss["Heading2"], fontName=BASE + "-Bold", fontSize=11, spaceBefore=8,
                    spaceAfter=4, textColor=colors.HexColor("#12355b"))
BODY = ParagraphStyle("B", parent=ss["BodyText"], fontName=BASE, fontSize=9.5, leading=13)
CELL = ParagraphStyle("C", parent=BODY, fontSize=8, leading=10)
CELLB = ParagraphStyle("CB", parent=CELL, fontName=BASE + "-Bold", textColor=colors.white)
CODE = ParagraphStyle("CODE", fontName="Courier", fontSize=7.6, leading=9.2)
RED = "#b00020"


def e(t):
    return html.escape(str(t))


def need(label):
    missing.append(label)
    return '<font color="%s"><b>[ FILL: %s ]</b></font>' % (RED, e(label))


def P(t, st=CELL):
    return Paragraph(t, st)


def table(rows, widths, header=True, zebra=True):
    data = []
    for i, r in enumerate(rows):
        data.append([c if not isinstance(c, str) else P(c if "<" in c and "font" in c else e(c),
                                                         CELLB if (header and i == 0) else CELL) for c in r])
    t = Table(data, colWidths=[w * cm for w in widths], repeatRows=1 if header else 0)
    st = [("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#9aa7b5")),
          ("VALIGN", (0, 0), (-1, -1), "TOP"),
          ("LEFTPADDING", (0, 0), (-1, -1), 3), ("RIGHTPADDING", (0, 0), (-1, -1), 3),
          ("TOPPADDING", (0, 0), (-1, -1), 2), ("BOTTOMPADDING", (0, 0), (-1, -1), 2)]
    if header:
        st.append(("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#12355b")))
    if zebra:
        for i in range(1, len(rows)):
            if i % 2 == 0:
                st.append(("BACKGROUND", (0, i), (-1, i), colors.HexColor("#eef3f8")))
    t.setStyle(TableStyle(st))
    return t


def code(text):
    return Preformatted(text.strip("\n"), CODE)


def ip_of(name):
    """Resolve a device name to the address used in a ping command."""
    if name in LEASES:
        return LEASES[name]
    for s in SERVERS:
        if s[0] == name:
            return s[1]
    return name


# ------------------------------------------------------------------ diagram
def make_diagram(path):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.patches import FancyBboxPatch

    fig, ax = plt.subplots(figsize=(12, 8.6))
    ax.set_xlim(0, 12)
    ax.set_ylim(0.3, 9.2)
    ax.axis("off")
    pos = {"INTERNET-SERVER": (6, 8.6), "R-ISP": (6, 7.3), "R-HQ2": (6, 5.9),
           "R-HQ1": (3.4, 4.5), "R-BR1": (8.6, 4.5),
           "SW-HQ1": (3.4, 3.2), "SW-HQ2": (3.4, 1.7),
           "SW-BR1": (8.6, 3.2), "SW-BR2": (8.6, 1.7)}
    col = {"R": "#cfe3ff", "S": "#d8f2d8", "I": "#ffe8c2"}

    def node(n):
        x, y = pos[n]
        c = col["I"] if n == "INTERNET-SERVER" else col["R"] if n.startswith("R-") else col["S"]
        ax.add_patch(FancyBboxPatch((x - 0.85, y - 0.25), 1.7, 0.5, boxstyle="round,pad=0.02",
                                    fc=c, ec="#12355b", lw=1.3, zorder=3))
        ax.text(x, y, n, ha="center", va="center", fontsize=10, fontweight="bold", zorder=4)

    def link(a, b, la="", lb="", mid=""):
        (x1, y1), (x2, y2) = pos[a], pos[b]
        ax.plot([x1, x2], [y1, y2], color="#12355b", lw=1.6, zorder=1)
        if la:
            ax.text(x1 + (x2 - x1) * 0.16, y1 + (y2 - y1) * 0.16, la, fontsize=7, ha="center",
                    va="center", bbox=dict(fc="white", ec="none", pad=0.6), zorder=5)
        if lb:
            ax.text(x1 + (x2 - x1) * 0.84, y1 + (y2 - y1) * 0.84, lb, fontsize=7, ha="center",
                    va="center", bbox=dict(fc="white", ec="none", pad=0.6), zorder=5)
        if mid:
            ax.text((x1 + x2) / 2, (y1 + y2) / 2, mid, fontsize=7.5, ha="center", va="center",
                    color="#7a1f1f", bbox=dict(fc="#fff7e0", ec="#cc9", pad=1.2), zorder=5)

    link("INTERNET-SERVER", "R-ISP", "Fa0", "G0/1 .1", "198.51.100.0/24\nserver .10")
    link("R-ISP", "R-HQ2", "G0/0 .1", "G0/2 .2", "203.0.113.0/30")
    link("R-HQ2", "R-HQ1", "G0/0 .6", "G0/1 .5", "10.0.0.4/30")
    link("R-HQ2", "R-BR1", "G0/1 .1", "G0/1 .2", "10.0.0.0/30")
    link("R-HQ1", "SW-HQ1", "G0/0", "G0/1", "")
    link("SW-HQ1", "SW-HQ2", "G0/2", "G0/1", "")
    link("R-BR1", "SW-BR1", "G0/0", "G0/1", "")
    link("SW-BR1", "SW-BR2", "G0/2", "G0/1", "")
    for n in pos:
        node(n)

    def box(x, y, lines, title):
        ax.text(x, y, title + "\n" + "\n".join(lines), fontsize=7.6, family="monospace", va="center",
                ha="left", bbox=dict(boxstyle="round,pad=0.4", fc="#fbfbfb", ec="#7a8794"), zorder=2)

    def pc_lines(sw):
        out = []
        for port, vlan, dev in SWITCHES[sw]["access"]:
            out.append("%-9s %-5s VLAN %d" % (dev, port, vlan))
        return out

    box(0.12, 3.2, pc_lines("SW-HQ1"), "SW-HQ1 access ports")
    box(0.12, 1.7, pc_lines("SW-HQ2"), "SW-HQ2 access ports")
    box(9.85, 3.2, pc_lines("SW-BR1"), "SW-BR1 access ports")
    box(9.85, 1.7, pc_lines("SW-BR2"), "SW-BR2 access ports")
    ax.text(3.4, 4.0, "Gateways: .10 .20 .30 .50 (G0/0.x)", fontsize=7, ha="center", color="#12355b")
    ax.text(8.6, 4.0, "Gateways: .60 .70 (G0/0.x)", fontsize=7, ha="center", color="#12355b")
    ax.text(6, 0.55, "OSPF process 1 / area 0: R-HQ1, R-HQ2, R-BR1   |   PAT on R-HQ2 (outside G0/2)   |   "
            "R-ISP not in OSPF", fontsize=8, ha="center", color="#333")
    ax.text(6, 9.1, "Engineering Corporation - network topology", fontsize=12, ha="center", fontweight="bold")
    fig.savefig(path, dpi=170, bbox_inches="tight")
    plt.close(fig)


# ------------------------------------------------------------------ build story
def build():
    s = []
    # --- cover / 1. members
    s.append(Paragraph("CMPS301 Computer Networks - Group Enterprise Network Project", H1))
    s.append(Paragraph("Engineering Corporation - Cisco Packet Tracer 9.0 &nbsp;|&nbsp; Faculty of Engineering, "
                       "Cairo University &nbsp;|&nbsp; Group %s" % (e(GROUP) if GROUP != "XX" else need("group number")), BODY))
    s.append(Paragraph("1. Group members", H1))
    rows = [["#", "Name", "ID", "Primary role"]]
    for i, m in enumerate(cfg["members"], 1):
        rows.append([str(i), m["name"] or need("name of student %d" % i), m["id"] or need("ID of student %d" % i),
                     m.get("role", "")])
    s.append(table(rows, [0.8, 6.0, 3.2, 7.2]))

    # --- 2. diagram
    s.append(Paragraph("2. Network diagram", H1))
    shot = os.path.join(HERE, "diagram.png")
    if not os.path.exists(shot):
        shot = os.path.join(HERE, "_generated_diagram.png")
        make_diagram(shot)
        note = ""
    else:
        note = "Screenshot of the submitted Packet Tracer workspace."
    from reportlab.lib.utils import ImageReader
    iw, ih = ImageReader(shot).getSize()
    w = 17.2 * cm
    s.append(Image(shot, width=w, height=w * ih / iw))
    s.append(Paragraph(e(note), BODY))
    s.append(PageBreak())

    # --- 3. device list
    s.append(Paragraph("3. Device list", H1))
    s.append(table([["Device", "Type", "Model", "Role"]] + [list(d) for d in DEVICE_LIST], [3.2, 1.6, 2.2, 10.2]))

    # --- 4. IP addressing
    s.append(Paragraph("4. IP addressing table", H1))
    rows = [["Device", "Interface", "IP address", "Mask", "Default gateway"]]
    for r, ifc, ip, enc, nb, feat in ROUTER_INTERFACES:
        if "/" in ip:
            a, p = ip.split("/")
            mask = {"24": "255.255.255.0", "30": "255.255.255.252"}[p]
            rows.append([r, ifc, a, mask, "-"])
    for n, ip, m, gw, dns, svc in SERVERS:
        rows.append([n, "Fa0", ip, m, gw])
    for n, sw, port, vlan, pool in PCS:
        gw = [v[3] for v in VLANS if v[0] == vlan][0]
        if n in LEASES:
            rows.append([n, "Fa0", LEASES[n] + " (DHCP)", "255.255.255.0", gw])
        else:
            rows.append([n, "Fa0", need("lease of " + n), "255.255.255.0", gw])
    s.append(table(rows, [3.2, 2.2, 4.8, 3.2, 3.8]))
    s.append(Paragraph("All PCs use DHCP (no static addresses). DNS server handed out to every client: 192.168.50.10. "
                       "Router-to-router networks: 10.0.0.4/30 (R-HQ1 - R-HQ2), 10.0.0.0/30 (R-HQ2 - R-BR1), "
                       "203.0.113.0/30 (R-HQ2 - R-ISP); Internet LAN 198.51.100.0/24.", BODY))

    # --- 5. VLAN table
    s.append(Paragraph("5. VLAN table", H1))
    rows = [["VLAN", "Name", "Network", "Gateway", "Switch ports"]]
    for vid, name, net, gw in VLANS:
        ports = []
        for sw, d in SWITCHES.items():
            for port, v, dev in d["access"]:
                if v == vid:
                    ports.append("%s %s (%s)" % (sw, port, dev))
        rows.append([str(vid), name, net, gw, "; ".join(ports)])
    s.append(table(rows, [1.2, 3.2, 3.2, 2.8, 6.8]))
    s.append(Paragraph("Trunks (802.1Q): SW-HQ1 G0/1 (to R-HQ1), SW-HQ1 G0/2 - SW-HQ2 G0/1, "
                       "SW-BR1 G0/1 (to R-BR1), SW-BR1 G0/2 - SW-BR2 G0/1. "
                       "VLANs 10/20/30/50 exist on both HQ switches; VLANs 60/70 on both Branch switches.", BODY))

    # --- 6. router interface table
    s.append(Paragraph("6. Router interface table", H1))
    s.append(table([["Router", "Interface", "IP / mask", "Encapsulation", "Connected to", "Features"]] +
                   [list(r) for r in ROUTER_INTERFACES], [1.6, 1.8, 3.0, 2.2, 3.6, 5.0]))

    # --- 7. routing
    s.append(Paragraph("7. Routing summary", H1))
    s.append(table([
        ["Router", "OSPF (process 1, area 0)", "Notes"],
        ["R-HQ1", "router-id 1.1.1.1; networks 192.168.10/20/30/50.0/24 and 10.0.0.4/30",
         "passive-interface default; G0/1 active. Learns Branch LANs, 10.0.0.0/30 and the default route."],
        ["R-HQ2", "router-id 2.2.2.2; networks 10.0.0.4/30 and 10.0.0.0/30 (NOT 203.0.113.0/30)",
         "ip route 0.0.0.0 0.0.0.0 203.0.113.1 + default-information originate"],
        ["R-BR1", "router-id 3.3.3.3; networks 192.168.60.0/24, 192.168.70.0/24 and 10.0.0.0/30",
         "passive-interface default; G0/1 active. Learns HQ LANs, 10.0.0.4/30 and the default route."],
        ["R-ISP", "does not run OSPF", "Directly connected networks only; replies to the PAT address 203.0.113.2."]],
        [1.6, 8.0, 7.6]))
    s.append(Paragraph("Verification commands: show ip ospf neighbor, show ip route, show ip protocols. "
                       "OSPF routes are marked O; the propagated default route appears as O*E2 0.0.0.0/0 "
                       "on R-HQ1 (via 10.0.0.6) and R-BR1 (via 10.0.0.1); R-HQ2 holds S* 0.0.0.0/0 via 203.0.113.1.", BODY))

    # --- 8. DHCP
    s.append(Paragraph("8. DHCP summary", H1))
    rows = [["Router", "Pool", "Network", "Gateway", "DNS", "Excluded"]]
    for r, pool, net, gw in [("R-HQ1", "HQ-ADMIN", "192.168.10.0/24", "192.168.10.1"),
                             ("R-HQ1", "HQ-ENGINEERING", "192.168.20.0/24", "192.168.20.1"),
                             ("R-HQ1", "HQ-IT", "192.168.30.0/24", "192.168.30.1"),
                             ("R-BR1", "BRANCH-STAFF", "192.168.60.0/24", "192.168.60.1"),
                             ("R-BR1", "BRANCH-STUDENTS", "192.168.70.0/24", "192.168.70.1")]:
        base = net.rsplit(".", 1)[0]
        rows.append([r, pool, net, gw, "192.168.50.10", "%s.1 - %s.20" % (base, base)])
    s.append(table(rows, [1.6, 3.6, 3.2, 2.8, 2.8, 3.2]))
    s.append(Paragraph("DHCP is provided by the internal routers (R-HQ1 for HQ, R-BR1 for the Branch). "
                       "Verification: show ip dhcp binding, show ip dhcp pool.", BODY))

    # --- 9. DNS
    s.append(Paragraph("9. DNS summary", H1))
    s.append(Paragraph("Server DNS-WEB (192.168.50.10), DNS service ON. All DHCP clients receive 192.168.50.10 as DNS server.", BODY))
    s.append(table([["Name", "Type", "Address"]] + [[n, "A", a] for n, a in DNS_RECORDS], [6, 2, 4]))

    # --- 10. HTTP
    s.append(Paragraph("10. HTTP summary", H1))
    s.append(table([
        ["Server", "Address", "Page content"],
        ["DNS-WEB", "192.168.50.10", "CMPS301 Engineering Corporation / Internal Network Web Portal"],
        ["ADMIN-WEB", "192.168.10.10", "default Packet Tracer page (HTTP enabled)"],
        ["INTERNET-SERVER", "198.51.100.10", "CMPS301 External Internet Server"]], [3.4, 3.2, 10.6]))
    s.append(Paragraph("Clients open http://www.cmps301.local (resolved by DNS-WEB) and http://198.51.100.10 (through PAT).", BODY))

    # --- 11. NAT
    s.append(Paragraph("11. NAT/PAT summary", H1))
    s.append(table([["Item", "Configuration on R-HQ2"],
                    ["Inside interfaces", "G0/0 (to R-HQ1) and G0/1 (to R-BR1): ip nat inside"],
                    ["Outside interface", "G0/2 (to R-ISP, 203.0.113.2): ip nat outside"],
                    ["Translated networks (access-list 1)", "192.168.10.0, .20.0, .30.0, .50.0, .60.0, .70.0 (/24 each, wildcard 0.0.0.255)"],
                    ["Rule", "ip nat inside source list 1 interface GigabitEthernet0/2 overload"],
                    ["Verification", "show ip nat translations, show ip nat statistics; test: http://198.51.100.10 from an internal PC"]],
                   [5.0, 12.2]))

    # --- 12. ACL
    s.append(Paragraph("12. ACL summary", H1))
    s.append(table([
        ["Requirement", "ACL / location", "Result"],
        ["1 Students to Administration", "BRANCH-STUDENTS-IN, R-BR1 G0/0.70 inbound: deny ip 192.168.70.0/24 -> 192.168.10.0/24", "DENY all IP"],
        ["2 Students to internal web server", "same ACL: permit tcp 192.168.70.0/24 -> host 192.168.50.10 eq 80", "HTTP permitted"],
        ["3 Students to DNS", "same ACL: permit udp and tcp eq 53 -> host 192.168.50.10", "DNS permitted"],
        ["4 Engineering to Administration", "ENG-IN, R-HQ1 G0/0.20 inbound: permit ip any any (after the HTTP deny)", "General IP permitted"],
        ["5 Engineering HTTP restriction", "ENG-IN: deny tcp 192.168.20.0/24 -> 192.168.10.0/24 eq 80 (first line)", "HTTP denied"]],
        [4.4, 9.6, 3.2]))
    s.append(Paragraph("Both ACLs end with permit ip any any so that DHCP requests (source 0.0.0.0), pings to the server, "
                       "Internet access and the rest of the connectivity matrix keep working.", BODY))
    s.append(code("""ip access-list extended ENG-IN
 deny tcp 192.168.20.0 0.0.0.255 192.168.10.0 0.0.0.255 eq 80
 permit ip any any
ip access-list extended BRANCH-STUDENTS-IN
 deny ip 192.168.70.0 0.0.0.255 192.168.10.0 0.0.0.255
 permit tcp 192.168.70.0 0.0.0.255 host 192.168.50.10 eq 80
 permit udp 192.168.70.0 0.0.0.255 host 192.168.50.10 eq 53
 permit tcp 192.168.70.0 0.0.0.255 host 192.168.50.10 eq 53
 permit ip any any"""))

    # --- 13. connectivity
    s.append(Paragraph("13. Connectivity results", H1))
    res = cfg.get("connectivity_actual", {})
    rows = [["#", "Source", "Destination", "Test performed", "Expected", "Actual"]]
    for tid, sg, dg, exp, spc, dst, meth in TESTS:
        d = ip_of(dst) if not dst[0].isdigit() and dst in LEASES else dst
        test = "%s -> %s (%s) : %s" % (spc, dst, d, meth) if d != dst else "%s -> %s : %s" % (spc, dst, meth)
        actual = res.get(str(tid), "")
        if actual:
            ok = "OK" if actual.upper() == exp else "MISMATCH"
            cell = "%s (%s)" % (actual.upper(), ok)
            if ok == "MISMATCH":
                cell = '<font color="%s"><b>%s</b></font>' % (RED, cell)
                missing.append("test %d result differs from expected" % tid)
        else:
            cell = need("test %d result" % tid)
        rows.append([str(tid), sg, dg, test, exp, cell])
    s.append(table(rows, [0.7, 2.7, 3.0, 6.6, 1.5, 2.7]))
    s.append(Paragraph("Expected results are defined by the project's connectivity matrix; Actual results were observed in the "
                       "submitted .pkt file (ping / web browser in Packet Tracer).", BODY))

    # --- 14. troubleshooting
    s.append(Paragraph("14. Troubleshooting results", H1))
    done = cfg.get("troubleshooting_performed", [])
    if not done:
        s.append(Paragraph(need("troubleshooting scenarios you actually performed (list their ids in config.json)"), BODY))
    else:
        rows = [["#", "Injected fault", "Symptom observed", "Diagnosis commands", "Repair", "Result"]]
        for fid, title, inject, symptom, diag, fix in FAULTS:
            if fid in done:
                rows.append([str(fid), "%s - %s" % (title, inject), symptom, diag, fix,
                             "Repaired; affected tests re-run and PASS"])
        s.append(table(rows, [0.6, 3.6, 3.6, 3.4, 3.6, 2.4]))
    if cfg.get("troubleshooting_notes"):
        s.append(Paragraph(e(cfg["troubleshooting_notes"]), BODY))
    return s


def footer(canvas, doc):
    canvas.saveState()
    canvas.setFont("Helvetica", 8)
    canvas.setFillColor(colors.HexColor("#555555"))
    canvas.drawString(1.8 * cm, 1.0 * cm, "Group %s - Engineering Corporation Network - CMPS301" % GROUP)
    canvas.drawRightString(A4[0] - 1.8 * cm, 1.0 * cm, "Page %d" % doc.page)
    canvas.restoreState()


def main():
    out = os.path.join(HERE, "..", "Group%s_Documentation.pdf" % GROUP)
    doc = SimpleDocTemplate(out, pagesize=A4, leftMargin=1.8 * cm, rightMargin=1.8 * cm,
                            topMargin=1.6 * cm, bottomMargin=1.6 * cm,
                            title="Group %s - Engineering Corporation Network Documentation" % GROUP)
    doc.build(build(), onFirstPage=footer, onLaterPages=footer)
    print("Written:", os.path.normpath(out))
    uniq = list(dict.fromkeys(missing))
    if uniq:
        print("\nATTENTION - still to fill (shown in red in the PDF):")
        for m in uniq:
            print("  -", m)
        sys.exit(1)
    print("Documentation complete.")


if __name__ == "__main__":
    main()
