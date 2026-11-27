"""Build the synthetic project document set for article 03.

Fictional project: North Quay Container Terminal, administration and operations buildings.
Every document, clause, value and query is invented. Run: python corpus/make_corpus.py
It writes corpus/docs/*.txt, corpus/site-copies/*.txt and corpus/register.csv.
"""
import csv
from pathlib import Path

HERE = Path(__file__).parent
PROJECT = "North Quay Container Terminal (NQT)"

# Each document: number, title, then revisions. A revision is (rev, date, status, {clause: (heading, text)}).
# Later revisions are written as changes to the previous one, the way a revision really happens.

VSS = {
    "1": ("Scope", "This specification covers the video surveillance system (VSS) for the administration and operations buildings, the gatehouse and the external yard perimeter, including cameras, network video recorders, storage, workstations and software."),
    "2": ("Standards", "The VSS shall comply with IEC 62676-4 for application guidelines and with ONVIF Profiles S, G and T for interoperability between cameras and recorders."),
    "3.1": ("Camera resolution", "All fixed cameras shall have a minimum resolution of 2 MP (1920 x 1080)."),
    "3.2": ("Low-light performance", "Cameras covering external areas shall provide colour images at 0.05 lux and monochrome images at 0.005 lux, with integral infrared illumination effective to 50 m."),
    "3.3": ("Environmental protection", "External cameras shall be rated at least IP66 to IEC 60529 and IK10 to IEC 62262, and shall operate from -10 degC to +55 degC."),
    "4.1": ("Recording mode and frame rate", "All cameras shall record continuously at 12.5 frames per second at full resolution. Event-triggered recording alone is not acceptable."),
    "5.1": ("Storage architecture", "Each network video recorder shall use RAID 6 storage with one hot-spare disk. Loss of any two disks in an array shall not cause loss of recordings."),
    "5.2": ("Recording retention", "Recordings from all cameras shall be retained for not less than 31 days at the frame rate and resolution given in 4.1."),
    "5.3": ("Export of recordings", "Exported recordings shall be in H.265 or H.264 format with a digital watermark and an exported audit record identifying the operator, time and cameras."),
    "6.1": ("Power", "Fixed cameras shall be powered by PoE+ to IEEE 802.3at. PTZ cameras shall be powered to IEEE 802.3bt Type 3. Local power supplies at camera positions are not permitted."),
    "7.1": ("Time synchronisation", "All cameras and recorders shall synchronise time by NTP from the OT network time servers defined in NQT-NET-SPC-020, with an accuracy of +/-100 ms."),
    "8.1": ("Testing", "Factory acceptance testing shall cover a 10 % sample of each camera type. Site acceptance testing shall cover every camera, including recorded image quality at night."),
}
VSS_C = {
    "3.1": ("Camera resolution", "All fixed cameras shall have a minimum resolution of 4 MP (2560 x 1440)."),
    "4.1": ("Recording mode and frame rate", "All cameras shall record continuously at 25 frames per second at full resolution. Event-triggered recording alone is not acceptable."),
    "5.2": ("Recording retention", "Recordings from all cameras shall be retained for not less than 90 days at the frame rate and resolution given in 4.1."),
}

ACS = {
    "1": ("Scope", "This specification covers the access control system (ACS): card readers, door controllers, door hardware interfaces, credentials, the management server and its interfaces with the fire alarm and video surveillance systems."),
    "3.1": ("Readers", "Card readers shall communicate with door controllers using OSDP version 2 with the secure channel enabled. Wiegand reader interfaces are not permitted."),
    "3.2": ("Credentials", "Credentials shall be MIFARE DESFire EV3 cards using diversified keys held by the employer."),
    "4.1": ("Door locking", "External doors shall use fail-secure locks. Doors on escape routes shall use fail-safe locks that release on loss of power and on fire alarm."),
    "4.2": ("Door alarms", "A door forced alarm shall be raised immediately. A door held open alarm shall be raised after 30 seconds, adjustable per door."),
    "5.1": ("Door controller power", "Each door controller shall have a sealed lead-acid or lithium battery giving not less than 4 hours of standby operation, including powering the locks it controls."),
    "6.1": ("Fire alarm interface", "On a fire alarm, all doors on escape routes shall release within 1 second. The release shall be hard-wired from the fire alarm control panel to the door power supplies and shall not depend on the ACS network or software."),
    "7.1": ("Event log", "The management server shall keep the event log online for not less than 12 months and archive it for 7 years."),
}

SCS0 = {
    "1": ("Scope", "This specification covers the structured cabling system (SCS): horizontal copper cabling, fibre backbone, telecom rooms (MDF and IDFs), patch panels, labelling and testing."),
    "4.1": ("Horizontal cabling", "Horizontal cabling shall be Category 6 U/UTP with LSZH sheath."),
    "4.2": ("Link length", "No permanent link shall exceed 90 m and no channel shall exceed 100 m."),
    "5.1": ("Fibre backbone", "The backbone between the MDF and each IDF shall be OM4 multimode fibre with a minimum of 12 cores."),
    "5.3": ("Fibre loss budget", "The loss budget shall be calculated with 3.5 dB/km at 850 nm, 0.75 dB per mated connector pair and 0.3 dB per splice."),
    "6.1": ("Labelling", "Labelling shall follow ANSI/TIA-606-C. Each port label shall take the form <building>-<IDF>-<panel>-<port>, for example ADM-IDF02-PP03-17."),
    "7.1": ("Testing", "Every permanent link shall be tested to its category with a level IIIe or better field tester. Every fibre core shall be tested in both directions."),
    "8.1": ("Spare capacity", "Each patch panel shall have at least 10 % spare ports after the final installation."),
    "8.2": ("Warranty", "The installer shall provide a 25-year manufacturer system warranty covering components and channel performance."),
}
SCS1 = {
    "4.1": ("Horizontal cabling", "Horizontal cabling shall be Category 6A U/FTP with LSZH sheath. Category 6 cable is not acceptable."),
    "5.1": ("Fibre backbone", "The backbone between the MDF and each IDF shall be OS2 single-mode fibre with a minimum of 24 cores."),
    "5.3": ("Fibre loss budget", "The loss budget shall be calculated with 0.4 dB/km at 1310 nm and 0.3 dB/km at 1550 nm, 0.5 dB per mated connector pair and 0.1 dB per splice."),
    "7.1": ("Testing", "Every permanent link shall be tested to Category 6A with a level IIIe or better field tester. Every fibre core shall be tested in both directions at 1310 nm and 1550 nm."),
    "8.1": ("Spare capacity", "Each patch panel shall have at least 20 % spare ports after the final installation."),
}

INS1 = {
    "1": ("Scope", "This specification gives the general requirements for field instruments on the NQT fuel and utilities areas: signals, hazardous area protection, enclosures, cabling, calibration and tagging."),
    "4.1": ("Signals", "Analogue transmitters shall use 4-20 mA with HART 7 superimposed."),
    "4.2": ("Failure signalling", "Transmitters shall signal failure to NAMUR NE 43: failure low at or below 3.6 mA and failure high at or above 21.0 mA. The failure direction shall be configured as stated on the instrument datasheet."),
    "5.1": ("Hazardous areas", "Instruments in Zone 1 shall be Ex db or Ex ia. In Zone 2, Ex ec and Ex ic are also acceptable. Equipment group IIB, temperature class T3 as a minimum."),
    "5.2": ("Enclosures", "Field instrument enclosures shall be rated at least IP66 and IP67 to IEC 60529."),
    "6.1": ("Cable glands", "Cable glands for Ex db enclosures shall be barrier glands. Gland material shall be nickel-plated brass."),
    "6.2": ("Instrument cable", "Instrument signal cable shall be individually and overall screened twisted pairs with 1.0 mm2 conductors."),
    "7.1": ("Calibration", "Each transmitter shall be calibrated at five points (0, 25, 50, 75 and 100 % of range), rising and falling, with certificates traceable to national standards."),
    "8.1": ("Tagging", "Instrument tags shall take the form <area>-<function><loop>, for example 100-PT-1001."),
}
INS2 = {
    "6.2": ("Instrument cable", "Instrument signal cable shall be individually and overall screened twisted pairs with 1.5 mm2 conductors."),
}

NET = {
    "1": ("Scope", "This specification covers the OT network for building and security systems: switches, VLANs, firewalls, time servers and the UPS systems in the MDF and IDF rooms."),
    "3.1": ("Segmentation", "The VSS, ACS, BMS and fire alarm graphics shall each be in their own VLAN. Routing between them shall pass through the OT firewall."),
    "3.2": ("IT/OT boundary", "Traffic between the corporate IT network and the OT network shall pass through a DMZ. The target security level is SL 2 to IEC 62443-3-3."),
    "4.1": ("Edge switches", "Edge switches shall be managed, support IEEE 802.3bt, and provide a PoE budget of at least 740 W per 48-port switch. At design, at least 30 % of each switch PoE budget shall remain spare."),
    "5.1": ("UPS autonomy", "UPS autonomy shall be 30 minutes at full load in each IDF and 60 minutes at full load in the MDF and server room."),
    "5.2": ("UPS type", "UPS units shall be online double-conversion. The MDF UPS shall be N+1 redundant."),
    "6.1": ("Time servers", "Two GPS-disciplined NTP time servers (stratum 1) shall be installed in the MDF, one on each core switch."),
}

FAS = {
    "1": ("Scope", "This specification defines the interfaces between the fire alarm system (FAS) and other building systems. The fire alarm system itself is specified in NQT-FAS-SPC-031."),
    "3.1": ("Interface method", "Interfaces from the fire alarm control panel to the ACS, BMS and HVAC shall be monitored volt-free contacts. Network interfaces shall be used for information only."),
    "3.2": ("Video surveillance interface", "On a fire alarm, cameras covering the alarm zone shall be called up on the security workstation through the BMS high-level interface. This interface is for information and is not part of any safety function."),
    "3.3": ("Cause and effect", "The fire alarm cause and effect matrix NQT-FAS-CE-001 governs every action. Where this specification and the matrix differ, the matrix prevails."),
    "4.1": ("Interface cabling", "Interface circuits shall use fire-resistant cable to BS EN 50200, classification PH120."),
}

TQ17 = {
    "Q": ("Query", "Reference NQT-NET-SPC-020 Rev A clause 5.1. The ACS door controllers in the IDFs take their battery charging supply from the IDF UPS. A 30 minute IDF autonomy does not cover the evacuation and search period agreed with the employer. Please confirm the IDF UPS autonomy."),
    "R": ("Response", "Clause 5.1 is amended: UPS autonomy in each IDF shall be 60 minutes at full load. The MDF and server room remain at 60 minutes. The specification will be updated at its next revision."),
}
TQ19 = {
    "Q": ("Query", "Reference NQT-ELV-SPC-003 Rev 1 clause 4.1. The contractor proposes Category 6 U/UTP horizontal cabling in place of Category 6A U/FTP, to reduce cost and containment size."),
    "R": ("Response", "Rejected. Clause 4.1 stands: horizontal cabling shall be Category 6A U/FTP."),
}

DOCS = [
    # number, title, type, revisions [(rev, date, status, clauses)], amends
    ("NQT-ELV-SPC-001", "Video Surveillance System Specification", "SPC",
     [("B", "2026-03-02", "Superseded", VSS), ("C", "2026-07-14", "Current", {**VSS, **VSS_C})], None),
    ("NQT-ELV-SPC-002", "Access Control System Specification", "SPC",
     [("1", "2026-04-11", "Current", ACS)], None),
    ("NQT-ELV-SPC-003", "Structured Cabling System Specification", "SPC",
     [("0", "2026-01-15", "Superseded", SCS0), ("1", "2026-05-20", "Current", {**SCS0, **SCS1})], None),
    ("NQT-INS-SPC-010", "Instrumentation General Specification", "SPC",
     [("1", "2026-02-09", "Superseded", INS1), ("2", "2026-06-30", "Current", {**INS1, **INS2})], None),
    ("NQT-NET-SPC-020", "OT Network and UPS Specification", "SPC",
     [("A", "2026-05-05", "Current", NET)], None),
    ("NQT-FAS-SPC-030", "Fire Alarm Interfaces Specification", "SPC",
     [("0", "2026-06-02", "Current", FAS)], None),
    ("NQT-TQ-017", "Technical query: IDF UPS autonomy", "TQ",
     [("0", "2026-09-03", "Approved", TQ17)], ("NQT-NET-SPC-020", "A", "5.1")),
    ("NQT-TQ-019", "Technical query: Category 6 in place of Category 6A", "TQ",
     [("0", "2026-09-18", "Rejected", TQ19)], ("NQT-ELV-SPC-003", "1", "4.1")),
]

ORDER = lambda c: [int(x) if x.isdigit() else x for x in c.split(".")]


def render(number, title, rev, date, clauses):
    lines = [PROJECT, f"{number}  {title}", f"Revision {rev}  |  {date}", ""]
    for c in sorted(clauses, key=ORDER):
        head, text = clauses[c]
        lines += [f"{c} {head}", text, ""]
    return "\n".join(lines)


def main():
    docs, site = HERE / "docs", HERE / "site-copies"
    docs.mkdir(exist_ok=True)
    site.mkdir(exist_ok=True)
    rows = []
    for number, title, kind, revs, amends in DOCS:
        for rev, date, status, clauses in revs:
            fname = f"{number}_Rev{rev}.txt"
            (docs / fname).write_text(render(number, title, rev, date, clauses), encoding="utf-8")
            rows.append({"doc_no": number, "title": title, "type": kind, "rev": rev, "date": date,
                         "status": status, "file": f"docs/{fname}",
                         "amends": "|".join(amends) if amends else ""})
    # An uncontrolled copy: Rev 0 of the cabling spec saved on the site share under a name with no revision.
    (site / "Structured cabling spec.txt").write_text(
        render("NQT-ELV-SPC-003", "Structured Cabling System Specification", "0", "2026-01-15", SCS0), encoding="utf-8")
    with open(HERE / "register.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    print(f"{len(rows)} controlled documents, 1 uncontrolled site copy")


if __name__ == "__main__":
    main()
