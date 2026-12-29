#!/usr/bin/env python3
"""Build the curated address dataset for Zhu Kezhen's diary.

Reads the diary corpus from ~/code/wenku-web/artifacts/corpus.db, matches
each curated address against the diary text, and writes data/addresses.csv.
"""
from __future__ import annotations

import csv
import hashlib
import json
import os
import re
import sqlite3
from pathlib import Path

ROOT = Path(__file__).resolve().parent
CORPUS = Path(os.environ.get(
    "WENKU_CORPUS", Path.home() / "code/wenku-web/artifacts/corpus.db"
))
OUT = ROOT / "data" / "addresses.csv"

ACCESSED = "2026-12-29"

# External sources used to justify inferred / normalized / approximate locations.
# Diary and Works citations stay in `sources_json`; these are verifiable web sources
# that were fetched or queried when the dataset was compiled.
SOURCES = {
    "cam_master": (
        "Master Addresses List (City of Cambridge open data, dataset vup6-kpwv)",
        "City of Cambridge GIS Department",
        "https://data.cambridgema.gov/General-Government/Master-Addresses-List/vup6-kpwv",
    ),
    "cba_k": (
        "Cambridge Buildings and Architects Database: Streets – K (Kennedy Street)",
        "Harvard University Archives / Harvard-Radcliffe Online Historical Reference Shelf (archived by Internet Archive)",
        "https://web.archive.org/web/20170330145548/http://hul.harvard.edu/lib/archives/refshelf/cba/k.html",
    ),
    "cba_s": (
        "Cambridge Buildings and Architects Database: Streets – S (Sumner Road; Sparks Street)",
        "Harvard University Archives / Harvard-Radcliffe Online Historical Reference Shelf (archived by Internet Archive)",
        "https://web.archive.org/web/20170330145558/http://hul.harvard.edu/lib/archives/refshelf/cba/s.html",
    ),
    "cba_l": (
        "Cambridge Buildings and Architects Database: Streets – L (Linnaean Street)",
        "Harvard University Archives / Harvard-Radcliffe Online Historical Reference Shelf (archived by Internet Archive)",
        "https://web.archive.org/web/20180117193829/http://hul.harvard.edu/lib/archives/refshelf/cba/l.html",
    ),
    "cba_m": (
        "Cambridge Buildings and Architects Database: Streets – M (Mellen Street)",
        "Harvard University Archives / Harvard-Radcliffe Online Historical Reference Shelf (archived by Internet Archive)",
        "https://web.archive.org/web/20180111152446/http://hul.harvard.edu/lib/archives/refshelf/cba/m.html",
    ),
    "cba_a": (
        "Cambridge Buildings and Architects Database: Streets – A (Agassiz Street)",
        "Harvard University Archives / Harvard-Radcliffe Online Historical Reference Shelf (archived by Internet Archive)",
        "https://web.archive.org/web/20180111032849/http://hul.harvard.edu/lib/archives/refshelf/cba/a.html",
    ),
    "cba_i": (
        "Cambridge Buildings and Architects Database: Streets – I (Irving Terrace)",
        "Harvard University Archives / Harvard-Radcliffe Online Historical Reference Shelf (archived by Internet Archive)",
        "https://web.archive.org/web/20170330145546/http://hul.harvard.edu/lib/archives/refshelf/cba/i.html",
    ),
    "crimson_boylston": (
        "Council Okays Name Change For Boylston/Kennedy Street",
        "The Harvard Crimson",
        "https://www.thecrimson.com/article/1981/10/20/council-okays-name-change-for-boylstonkennedy",
    ),
    "chc_n10": (
        "Neighborhood Ten Association Collection Finding Aid",
        "Cambridge Historical Commission",
        "https://www.cambridgema.gov/-/media/Files/historicalcommission/pdf/findingaids/fa_neighborhood10.pdf",
    ),
    "chc_buckner": (
        "Black History Month 2023: Reverend Henry Buckner",
        "Cambridge Historical Commission",
        "https://cambridgehistoricalcommission.blog/2023/02/15/black-history-month-2023-reverend-henry-buckner/",
    ),
    "stpaul_history": (
        "St. Paul History",
        "St. Paul A.M.E. Church, Cambridge, Massachusetts",
        "https://st-paul-ame.org/st-paul-history",
    ),
    "license_2021": (
        "Cambridge License Commission Agenda, May 27, 2021 — Harvard College Dormitories",
        "City of Cambridge License Commission",
        "https://www.cambridgema.gov/-/media/files/licensecommission/agendas/2021/052721agendaedited.pdf",
    ),
    "crimson_1908": (
        "Directory of Freshmen",
        "The Harvard Crimson",
        "https://www.thecrimson.com/article/1908/10/7/directory-of-freshmen-pthe-following-is",
    ),
    "fairbank_obit": (
        "John King Fairbank (1907–1991), Obituaries",
        "The China Quarterly / Cambridge University Press",
        "https://www.cambridge.org/core/services/aop-cambridge-core/content/view/4031B831D7A908FAEE3DAB8826A2E175/S002191180004729Xa.pdf/john-king-fairbank-1907-1991.pdf",
    ),
    "crimson_alumni_1947": (
        "Plans to Establish Alumni Center Progress; Clubhouse May Be Used",
        "The Harvard Crimson",
        "https://www.thecrimson.com/article/1947/2/27/plans-to-establish-alumni-center-progress",
    ),
    "crimson_alumni_hist": (
        "The Harvard Alumni Bulletin: Since 1898",
        "The Harvard Crimson",
        "https://www.thecrimson.com/article/1776/1/22/the-harvard-alumni-bulletin-since-1898",
    ),
    "bos_streetbook": (
        "Street Book: A–Z Street List (March 2026)",
        "City of Boston Public Works Department",
        "https://www.boston.gov/sites/default/files/file/2026/03/StBk-A-Z-St-List-March-2026.pdf",
    ),
    "brookline_winthrop": (
        "Winthrop Road (Brookline Buildings)",
        "Brookline Historical Society",
        "https://brooklinehistory.omeka.net/exhibits/show/brookline-buildings/w/winthrop-road",
    ),
    "blc_stables": (
        "The Richards-Follett-Pfaff Stables, 39 Stanhope Street — Boston Landmarks Commission Study Report",
        "Boston Landmarks Commission, City of Boston",
        "http://bostonpreservation.org/sites/default/files/2021-09/Richards-Follett-Pfaff%20%28Stanhope%29%20Study%20Report_final.pdf",
    ),
    "melrose_1940": (
        "List of Persons in the City of Melrose, Mass., 1940 (digitized city directory)",
        "Melrose Public Library / NOBLE Digital Heritage (Internet Archive)",
        "https://archive.org/details/listofpersonsinc1940melr",
    ),
    "melrose_assessor": (
        "Property Assessment Data — City of Melrose, MA (Patriot Properties WebPro)",
        "City of Melrose Board of Assessors / Catalis",
        "https://melrose.patriotproperties.com/search.asp",
    ),
}


def src(key: str, supports: str) -> dict:
    """Build one external-citation object for `location_sources_json`."""
    title, publisher, url = SOURCES[key]
    return {"title": title, "publisher": publisher, "url": url,
            "accessed": ACCESSED, "supports": supports}


# area: Cambridge | Boston | Nearby
# type: own | residence | medical | institution | business | restaurant
# Each row: id, address (as canonically written), city, state, area, type,
#           occupant, context, notes, patterns (regexes matched against diary text)
ROWS = [
    # ---------------- Cambridge (36) ----------------
    dict(id="cam-64-oxford", address="64 Oxford St", city="Cambridge", area="Cambridge", type="own",
         occupant="竺可桢",
         context="Zhu's student lodging (c. 1916–17), landlord unnamed; revisited in 1947, already demolished by 1933; recalled in 1967",
         notes="Text also writes 牛津街64号. Site now Harvard's McKay engineering area; Zhu notes the old house was already gone by 1933 (1947-02-23; see also 1947-03-15). Marker is the current 64 Oxford St address point/parcel, approximate for the historic lodging.",
         location_basis="inferred",
         location_sources=[
             src("cam_master", "Official address points list the modern '64 Oxford St' parcel used for the marker; it is not the demolished 1910s lodging (see diary 1947-02-23)."),
         ],
         patterns=[r"64\s+Oxford", r"牛津街\s*64"]),
    dict(id="cam-28-mellen", address="28 Mellen St", city="Cambridge", area="Cambridge", type="own",
         occupant="竺可桢; 杨兆龙",
         context="Zhu lived here for a year as a student; later he visited 杨兆龙 here in 1947",
         notes="Diary also spells the street 'Mellon' (1947-02-23). City of Cambridge address data lists Mellen Street; 28 Mellen St is an OSM building but is not in the current City Master Addresses List (which lists 26 and 30 Mellen St).",
         location_basis="inferred",
         location_sources=[
             src("cam_master", "Official address points list Mellen Street and nos. 10, 26 and 30 Mellen St (no 28 Mellen St in the current list); no 'Mellon Street'."),
             src("cba_m", "Street history: 'MELLEN STREET through street 1847 ... laid out 1627 Mass Ave -- 53 Oxford St & named; named for Mellen John'."),
             src("crimson_1908", "1908 Harvard freshman directory lists students at '16 Mellen St' and '26 Mellen St', corroborating the Mellen spelling."),
         ],
         patterns=[r"28\s+Mell(?:en|on)"]),
    dict(id="cam-331-harvard", address="331 Harvard St", city="Cambridge", area="Cambridge", type="own",
         occupant="卞学鐄 (Theodore Pian), 赵如兰 (Rulan Chao); later 李方桂",
         context="Zhu stayed with the Pians Feb 14–Mar 29, 1947 (first night, Feb 13, at the Faculty Club); later the Li family lived here",
         notes="", patterns=[r"331\s+Harvard", r"Harvard\s+St\.?\s*(?:三三一|331)"]),
    dict(id="cam-27-walker", address="27 Walker St", city="Cambridge", area="Cambridge", type="own",
         occupant="赵元任 (Y. R. Chao), 杨步伟",
         context="Zhao Yuanren's home; Zhu stayed here Mar 29–May 6, 1947",
         notes="", patterns=[r"27\s+Walker", r"Walker\s+St\.?\s*(?:廿七|27)", r"自赵家出发"]),
    dict(id="cam-10-mellen", address="10 Mellen St", city="Cambridge", area="Cambridge", type="residence",
         occupant="秦元勋", context="Address in 1945 通讯录",
         notes="Printed '10 Mellon St.'; City Master Addresses List confirms 10 Mellen St (no Mellon Street).",
         location_basis="inferred",
         location_sources=[
             src("cam_master", "Official address points list '10 Mellen St'; no 'Mellon Street'."),
             src("cba_m", "Street history: MELLEN STREET laid out and named in 1847 for John Mellen."),
         ],
         patterns=[r"10\s+Mell(?:en|on)"]),
    dict(id="cam-30-mellen", address="30 Mellen St", city="Cambridge", area="Cambridge", type="residence",
         occupant="裘开明", context="Qiu Kaiming's home; Zhu visited in 1947",
         notes="Printed 'Mellon St. 30号' in 1947; City Master Addresses List confirms 30 Mellen St.",
         location_basis="inferred",
         location_sources=[
             src("cam_master", "Official address points list '30 Mellen St'; no 'Mellon Street'."),
             src("cba_m", "Street history: MELLEN STREET laid out and named in 1847 for John Mellen."),
         ],
         patterns=[r"30\s+Mell(?:en|on)"]),
    dict(id="cam-149-austin", address="149 Austin St", city="Cambridge", area="Cambridge", type="residence",
         occupant="郑子政 (Kwan Yu Cheng)", context="Address in 1937–38 通讯录",
         notes="Austin Street was renamed Bishop Allen Drive in 1974 (St. Paul A.M.E. Church dates the dedication to 27 Oct 1974; CHC blog gives 1974); modern address 149 Bishop Allen Dr. City Master Addresses List has 149 Bishop Allen Dr and no Austin Street (only Austin Pk).",
         location_basis="inferred",
         location_sources=[
             src("chc_buckner", "States 'In 1974, Austin Street was renamed Bishop Allen Drive, after the founder of the A.M.E. Church in America'."),
             src("stpaul_history", "States that on October 27, 1974, Austin Street was dedicated and renamed Bishop Richard Allen Drive."),
             src("cam_master", "Official address points list '149 Bishop Allen Dr'; no Austin Street remains (only Austin Pk addresses)."),
         ],
         query="149 Bishop Allen Dr, Cambridge, MA 02139, USA",
         patterns=[r"149\s+Austin"]),
    dict(id="cam-24-agassiz", address="24 Agassiz St", city="Cambridge", area="Cambridge", type="residence",
         occupant="钱兆林", context="Zhu met him on the bus to MIT; he was studying chemical engineering at MIT",
         notes="Diary prints '24 Agassy St.' (1947-02-28); City Master Addresses List has 24 Agassiz St.",
         location_basis="inferred",
         location_sources=[
             src("cam_master", "Official address points list '24 Agassiz St'; no Agassy Street."),
             src("cba_a", "Street history: 'AGASSIZ STREET ... 1886 laid out 15 Linnaean St -- 30 Lancaster St & named; named for Agassiz Louis 1807-1873'."),
         ],
         patterns=[r"24\s+Agas"]),
    dict(id="cam-5-boylston", address="5 Boylston St", city="Cambridge", area="Cambridge", type="medical",
         occupant="Neil F. MacDonald", context="Dentist in Harvard Square; Zhu saw him repeatedly in 1947",
         notes="Boylston Street was renamed John F. Kennedy Street in 1982 (Harvard's Cambridge Buildings street history: '1982 changed to John F Kennedy Street'; the City Council voted in Oct 1981, with signs to go up 29 May 1982); modern address 5 JFK St.",
         location_basis="inferred",
         location_sources=[
             src("cba_k", "Street history: '... 1882 changed to Boylston Street .....1982 changed to John F Kennedy Street; named for Kennedy John Fitzgerald 1917-1963 president'."),
             src("crimson_boylston", "October 1981 report: the Cambridge City Council voted to rename Boylston St for John F. Kennedy, postponing the change so new signs could be erected on 29 May (1982), Kennedy's birthday."),
             src("chc_n10", "Cambridge Historical Commission finding aid describes Neighborhood Ten as bounded by 'J.F. Kennedy Street (formerly Boylston Street)'."),
             src("cam_master", "Official address points list '5 JFK St' and no Boylston Street."),
         ],
         query="5 JFK St, Cambridge, MA 02138, USA",
         manual={"lat": "42.3733404", "lon": "-71.1196405",
                 "label": "5 JFK St (formerly 5 Boylston St), Cambridge, MA 02138 — US Census Geocoder",
                 "precision": "building"},
         patterns=[r"5\s+Boylston", r"Boylston\s*(?:St\.?|路|街)?\s*[五5]"]),
    dict(id="cam-56-boylston", address="56 Boylston St", city="Cambridge", area="Cambridge", type="residence",
         occupant="罗志儒 (C. Y. Lo)", context="Address in 1936–37 通讯录",
         notes="Boylston Street was renamed John F. Kennedy Street in 1982 (Harvard's Cambridge Buildings street history: '1982 changed to John F Kennedy Street'; the City Council voted in Oct 1981, with signs to go up 29 May 1982); modern address 56 JFK St.",
         location_basis="inferred",
         location_sources=[
             src("cba_k", "Street history: '... 1882 changed to Boylston Street .....1982 changed to John F Kennedy Street; named for Kennedy John Fitzgerald 1917-1963 president'."),
             src("crimson_boylston", "October 1981 report: the Cambridge City Council voted to rename Boylston St for John F. Kennedy, postponing the change so new signs could be erected on 29 May (1982), Kennedy's birthday."),
             src("chc_n10", "Cambridge Historical Commission finding aid describes Neighborhood Ten as bounded by 'J.F. Kennedy Street (formerly Boylston Street)'."),
             src("cam_master", "Official address points list '56 JFK St' and no Boylston Street."),
         ],
         query="56 JFK St, Cambridge, MA 02138, USA",
         manual={"lat": "42.3718838", "lon": "-71.1206652",
                 "label": "56 JFK St (formerly 56 Boylston St), Cambridge, MA 02138 — US Census Geocoder",
                 "precision": "building"},
         patterns=[r"56\s+Boylston"]),
    dict(id="cam-1640-cambridge", address="1640 Cambridge St", city="Cambridge", area="Cambridge", type="residence",
         occupant="戴振铎 (C. T. Tai)", context="Address in 1947 在欧美接洽的教授",
         notes="", patterns=[r"1640\s+Cambridge"]),
    dict(id="cam-1683-cambridge", address="1683 Cambridge St", city="Cambridge", area="Cambridge", type="residence",
         occupant="陈衡哲 (Sophia Chen)", context="Zhu visited Chen Hengzhe and her children in 1947",
         notes="", patterns=[r"1683\s+Cambridge", r"Cambridge\s+St\.?\s*1683"]),
    dict(id="cam-92-columbia", address="92 Columbia St", city="Cambridge", area="Cambridge", type="residence",
         occupant="朱福炘 (Fu-Hsing Chu)", context="Address in 1948 通讯录",
         notes="", patterns=[r"92\s+Columbia"]),
    dict(id="cam-56-concord", address="56 Concord Ave", city="Cambridge", area="Cambridge", type="residence",
         occupant="Emma L. Ward", context="Address in 1939 通讯录",
         notes="", patterns=[r"56\s+Concord"]),
    dict(id="cam-19-garden", address="19 Garden St", city="Cambridge", area="Cambridge", type="residence",
         occupant="Marion DeC. Ward", context="Zhu's former teacher's sister; Whitefield Building/House, No. 3",
         notes="", patterns=[r"19\s+Garden", r"Garden\s+St\.?\s*19"]),
    dict(id="cam-60-garden", address="60 Garden St", city="Cambridge", area="Cambridge", type="institution",
         occupant="Harvard College Observatory; Smithsonian Astrophysical Observatory",
         context="Zhu visited 张子春 at the Harvard College Observatory in 1947; received a Smithsonian letter from this address in 1969",
         notes="", patterns=[r"60\s+Garden", r"Garden\s+St\.?\s*(?:No\.\s*)?60"]),
    dict(id="cam-310-garfield", address="310 Garfield St", city="Cambridge", area="Cambridge", type="residence",
         occupant="叶楷", context="Address in 1948 通讯录",
         notes="Printed '310 Garfield St.' in the 1948 通讯录 (confirmed in scan; pp. 330–338). No 310 Garfield St in the current City of Cambridge Master Addresses List; geocoders return only the Garfield Street centroid, so the marker is street-level and the exact house is unverified.",
         location_basis="inferred",
         location_sources=[
             src("cam_master", "Official address points list Garfield Street addresses (e.g., 16–81 Garfield St) but no 310 Garfield St, so the house number cannot be located in current city data; mapped to the street centroid only."),
         ],
         query="Garfield Street, Cambridge, MA 02140, USA",
         patterns=[r"310\s+Garfield"]),
    dict(id="cam-44-holyoke", address="Apley Court (16 Holyoke St)", city="Cambridge", area="Cambridge", type="residence",
         occupant="吴文泷, 秦元勋", context="Harvard dorm (Apley Court), room 44; Zhu called on them in 1947",
         notes="Diary: 'Holyoke St. Apley Court 44号' (1947-03-07) — 44 is the room/suite; Apley Court's street address is 16 Holyoke St. Diary also mentions '51 Apley Court' (another room, 1947-03-20).",
         location_basis="inferred",
         location_sources=[
             src("license_2021", "City License Commission agenda lists Harvard College dormitory 'Apley Court — 16 Holyoke Street, Cambridge, MA 02138' (licence 10824)."),
         ],
         query="16 Holyoke St, Cambridge, MA 02138, USA",
         patterns=[r"Apley\s+Court\s+44", r"44\s+Holyoke"]),
    dict(id="cam-8-irving", address="8 Irving Terrace", city="Cambridge", area="Cambridge", type="residence",
         occupant="张宝堃 (Pao-Kun Chang)", context="Zhu visited Zhang Baokun here in 1947",
         notes="1948 通讯录 prints '8 Irony Terrace' (OCR/typo); 1947 entries print Irving Terrace. City Master Addresses List has 8 Irving Ter (official abbreviation).",
         location_basis="inferred",
         location_sources=[
             src("cam_master", "Official address points list '8 Irving Ter'; no Irony Terrace."),
             src("cba_i", "Street history: 'IRVING TERRACE ... 1886 permit laid out 23 Irving St -- 10 Sumner Rd & named Irving Place .....1897 Camb directory changed to Irving Terrace'."),
         ],
         patterns=[r"8\s+Irving\s+Terrace", r"Irving\s+Terrace\s*(?:8|八)", r"Irving Terrace\s+8", r"8\s+Irony\s+Terrace"]),
    dict(id="cam-13-kirkland", address="13 Kirkland St", city="Cambridge", area="Cambridge", type="residence",
         occupant="Richards and wife", context="Zhu visited Prof. Richards and his wife in 1947",
         notes="", patterns=[r"13\s+Kirkland"]),
    dict(id="cam-42-kirkland", address="42 Kirkland St", city="Cambridge", area="Cambridge", type="residence",
         occupant="吴纪先 (C. H. Wu)", context="Address in 1947 在欧美接洽的教授",
         notes="Printed '42 Kirkland, Camb.'", patterns=[r"42\s+Kirkland"]),
    dict(id="cam-52-kirkland", address="52 Kirkland St", city="Cambridge", area="Cambridge", type="residence",
         occupant="许心武", context="Zhu visited Xu Xinwu in 1947",
         notes="", patterns=[r"52\s+Kirkland", r"Kirkland\s+St\.?\s*52"]),
    dict(id="cam-27-linnean", address="27 Linnean St", city="Cambridge", area="Cambridge", type="residence",
         occupant="G. N. Steiger and wife", context="Zhu visited in 1947 and 1947-05-04",
         notes="Modern street spelling is Linnaean St; diary writes 'Linnean St.' (1947-04-17) and 'Linneaus St.' (1947-05-04). City Master Addresses List has 27 Linnaean St and no Linnean Street.",
         location_basis="inferred",
         location_sources=[
             src("cam_master", "Official address points list '27 Linnaean St' and no Linnean Street."),
             src("cba_l", "Street history: 'LINNAEAN STREET ... 1846 deed changed Linnaean Street; named for Linné Carl von 1707-1778 botanist'."),
         ],
         query="27 Linnaean St, Cambridge, MA 02138, USA",
         patterns=[r"27\s+Linne", r"Linne(?:an|aus)\s+St\.?\s*27"]),
    dict(id="cam-290-mass", address="290 Massachusetts Ave", city="Cambridge", area="Cambridge", type="residence",
         occupant="郑子政; 钮因美; 赵忠尧; 钟士模; 叶允竞",
         context="Apartment building near Central Square used by several Chinese scholars (1939–1947)",
         notes="1938 list prints '90 Mass. Ave.' for 郑子政's Suite 8 ; 1939 gives 290 and 1946 gives 290 for 钮因美 (Room 7); 1947 diary entries also use 290 (e.g., 1947-03-03, 1947-03-18). 90 is most likely a typo: City Master Addresses List has 290 Massachusetts Ave and no 90 Massachusetts Ave. Treated as one place.",
         location_basis="inferred",
         location_sources=[
             src("cam_master", "Official address points list '290 Massachusetts Ave' and no 90 Massachusetts Ave, corroborating 290 as the real address and 90 as a likely typo."),
         ],
         patterns=[r"290\s+Mass", r"Mass\.\s*Ave\.?\s*290", r"Massachusetts\s+Ave\.?\s*290", r"(?<!2)90\s+Mass\.\s*Ave"]),
    dict(id="cam-1374-mass", address="1374 Massachusetts Ave", city="Cambridge", area="Cambridge", type="residence",
         occupant="Emma L. Ward", context="Address in 1936 通讯录",
         notes="", patterns=[r"1374\s+Massachusetts"]),
    dict(id="cam-2225-mass", address="2225 Massachusetts Ave", city="Cambridge", area="Cambridge", type="business",
         occupant="Feiber Instrument Co.", context="Instrument supplier; letter addressed here (1942 diary)",
         notes="", patterns=[r"2225\s+Mass"]),
    dict(id="cam-330-mt-auburn", address="330 Mount Auburn St", city="Cambridge", area="Cambridge", type="institution",
         occupant="Cambridge Hospital", context="Zhu had X-rays taken here in 1947",
         notes="Diary uses both '330 Mount Auburn St.' and 'Mt. Auburn St. 330'; City Master Addresses List records the address as '330 Mt Auburn St' (official abbreviation).",
         location_basis="inferred",
         location_sources=[
             src("cam_master", "Official address points list '330 Mt Auburn St', corroborating the street and number in the City's abbreviated form."),
         ],
         patterns=[r"330\s+(?:Mount |Mt\.?\s+)?Auburn", r"(?:Mount\s+|Mt\.?\s+)?Auburn\s+St\.?\s*(?:330|330\s*号)"]),
    dict(id="cam-2-prescott", address="2 Prescott St", city="Cambridge", area="Cambridge", type="residence",
         occupant="顾培慕", context="Zhu dined at Gu Peimu's apartment (Apt. 12) in 1947",
         notes="", patterns=[r"2\s+Prescott", r"Prescott\s*二号"]),
    dict(id="cam-81-sparks", address="81 Sparks St", city="Cambridge", area="Cambridge", type="medical",
         occupant="Charles F. Walcott", context="Physician; Zhu consulted him and he arranged X-rays in 1947",
         notes="Diary prints '81 Sparks St.' (1947-02-19) and 'Sparke St. 81' (1947-03-06). City Master Addresses List has Sparks Street but does not list no. 81; the marker uses OSM's building at 81 Sparks St.",
         location_basis="inferred",
         location_sources=[
             src("cam_master", "Official address points confirm Sparks Street (e.g., 80, 85, 86, 88 Sparks St) but contain no '81 Sparks St' entry; OSM supplies the 81 Sparks St building point."),
             src("cba_s", "Street history: 'SPARKS STREET ... 1851 Camb directory (name) Sparks Street [1]; named for Sparks Jared 1789-1866'."),
         ],
         patterns=[r"81\s+Spark", r"Spark[e]?s?\s+St\.?\s*81"]),
    dict(id="cam-12-summer", address="12 Sumner Road", city="Cambridge", area="Cambridge", type="residence",
         occupant="张宝堃 (Pao-Kun Chang)", context="Address in 1948 通讯录",
         notes="Printed '12 Summer Road' in the 1948 通讯录 (pp. 330–338, confirmed in scan); no Summer Road in Cambridge. Mapped to 12 Sumner Road: City Master Addresses List has 12 Sumner Rd and no Summer Road; 1908 Harvard Crimson directory lists a freshman at 12 Sumner Road; Harvard's Cambridge Buildings street history records Sumner Street renamed Sumner Road in 1906. Diary 1947-03-30 separately recalls Chinese students living on Sumner Road in 1916.",
         location_basis="inferred",
         location_sources=[
             src("cam_master", "Official address points list '12 Sumner Rd' and no Summer Road."),
             src("crimson_1908", "1908 Harvard Crimson 'Directory of Freshmen' lists 'Boothby, R E, 12 Sumner Road' (and 'Conovitz, M, 5 Sumner Road'), showing 12 Sumner Road was an established Cambridge student address."),
             src("cba_s", "Street history: 'SUMNER ROAD ... 1838 laid out ... & named Sumner Street; named for Sumner Wm Hyslop .....1906 changed to Sumner Road'."),
         ],
         query="12 Sumner Rd, Cambridge, MA 02138, USA",
         patterns=[r"12\s+Summer\s+Road"]),
    dict(id="cam-21-trowbridge", address="21 Trowbridge St", city="Cambridge", area="Cambridge", type="residence",
         occupant="罗志儒 (C. Y. Lo)", context="Address in 1936 通讯录",
         notes="", patterns=[r"21\s+Trowbridge"]),
    dict(id="cam-91-trowbridge", address="91 Trowbridge St", city="Cambridge", area="Cambridge", type="residence",
         occupant="吴尊爵", context="Zhu dined at Wu Zunjue's home in 1947",
         notes="", patterns=[r"91\s+Trowbridge", r"Trowbridge\s+St\.?\s*91"]),
    dict(id="cam-66-wendell", address="66 Wendell St", city="Cambridge", area="Cambridge", type="residence",
         occupant="郝守谦 (S. C. Ho)", context="Address in 1947–48 通讯录",
         notes="",
         patterns=[r"66\s+Wendell"]),
    dict(id="cam-41-winthrop", address="41 Winthrop St", city="Cambridge", area="Cambridge", type="residence",
         occupant="John K. Fairbank, Wilma Fairbank", context="Zhu visited the Fairbanks here in 1947; recalled in 1972",
         notes="1972 entry prints '211 Winthrop St.' ; original volume (vol. 21 p. 129) confirms 211 in print, but the Fairbank house was 41 Winthrop St (1947-03-20, prints 41). The China Quarterly obituary places the Fairbanks at 41 Winthrop Street; City Master Addresses List has 41 Winthrop St and no 211 Winthrop St. Treated as one place.",
         location_basis="inferred",
         location_sources=[
             src("fairbank_obit", "Obituary of John King Fairbank: on his return to Harvard in 1936, 'Soon he and Wilma were ensconced in their house at 41 Winthrop Street'."),
             src("cam_master", "Official address points list '41 Winthrop St' and no 211 Winthrop St."),
         ],
         patterns=[r"41\s+Winthrop", r"Winthrop\s+St\.?\s*41", r"211\s+Winthrop"]),
    dict(id="cam-18-brattle", address="18 Brattle St", city="Cambridge", area="Cambridge", type="business",
         occupant="University Travel Co. (Irving Hedtler)", context="Zhu booked travel tickets here in 1947",
         notes="", patterns=[r"18\s+Brattle", r"Brattle\s+St\.?\s*18"]),
    dict(id="cam-54-dunster", address="54 Dunster St", city="Cambridge", area="Cambridge", type="institution",
         occupant="Harvard Alumni Bulletin",
         context="Subscription address given in 1948 杂记: 'Harvard Alum. Bull. ... (54 Duister St., Cambridge)'",
         notes="Printed '54 Duister St.' (pp. 312–319); likely Dunster St. Occupant verified: the Harvard Crimson (27 Feb 1947) reported the Alumni Bulletin occupied part of the first floor at 54 Dunster Street, and a later Crimson history notes the Bulletin's staffs were housed there until 1954. City Master Addresses List has 54 Dunster St and no Duister Street.",
         location_basis="inferred",
         location_sources=[
             src("crimson_alumni_1947", "Reports that the University's building at 54 Dunster Street housed the Harvard Alumni Bulletin, which would 'continue to occupy part of the first floor of the Dunster Street building'."),
             src("crimson_alumni_hist", "History of the Harvard Alumni Bulletin: the University offered to house both staffs at 54 Dunster Street, now the site of the Student Activities Center; the Bulletin moved to Wadsworth House in 1954."),
             src("cam_master", "Official address points list '54 Dunster St'; no Duister Street."),
         ],
         patterns=[r"54\s+Dui?ster"]),
    dict(id="cam-675-concord", address="675 Concord Ave", city="Cambridge", area="Cambridge", type="business",
         occupant="Feiber Instrument Co.", context="Instrument supplier; letter addressed here 4 Feb 1941",
         notes="Letter in vol. 24.", series="works",
         patterns=[r"675\s+Concord"]),
    dict(id="cam-2-divinity", address="2 Divinity Ave", city="Cambridge", area="Cambridge", type="institution",
         occupant="张宝堃 (Pao-Kun Chang)",
         context="Address in 10 Feb 1949 letter to 赵元任: send $50 to Zhang Baokun at the Institute of Geographical Exploration",
         notes="Letter in vol. 24.", series="works",
         patterns=[r"No\.\s*2\s+Divinity", r"2\s+Divinity"]),

    # ---------------- Boston (29) ----------------
    dict(id="bos-266-beacon", address="266 Beacon St", city="Boston", area="Boston", type="medical",
         occupant="Reed Horwood", context="One of three Boston doctors recommended to Zhu in 1947",
         notes="", patterns=[r"266\s+Beacon"]),
    dict(id="bos-311-beacon", address="311 Beacon St", city="Boston", area="Boston", type="medical",
         occupant="John Graham", context="One of three Boston doctors recommended to Zhu in 1947",
         notes="", patterns=[r"311\s+Beacon"]),
    dict(id="bos-20-berkeley", address="20 Berkeley St", city="Boston", area="Boston", type="residence",
         occupant="Arthur Holcombe (何尔康) and wife", context="Zhu had tea at the Holcombes' in 1947",
         notes="", patterns=[r"20\s+Berkeley"]),
    dict(id="bos-144-boylston", address="144 Boylston St", city="Boston", area="Boston", type="business",
         occupant="Chickering & Sons (A. A. Krebs)", context="Piano shopping, April 1947",
         notes="", query="144 Boylston St, Boston, MA 02116, USA", patterns=[r"144\s+Boylston"]),
    dict(id="bos-160-boylston", address="160 Boylston St", city="Boston", area="Boston", type="business",
         occupant="Baldwin Piano Co. (Dan Sullivan)", context="Piano shopping, April 1947",
         notes="", query="160 Boylston St, Boston, MA 02116, USA", patterns=[r"160\s+Boylston"]),
    dict(id="bos-162-boylston", address="162 Boylston St", city="Boston", area="Boston", type="business",
         occupant="M. Steinert & Sons Co. (J. W. Mahoney)", context="Zhu bought a piano here in 1947",
         notes="", query="162 Boylston St, Boston, MA 02116, USA", patterns=[r"162\s+Boylston", r"Boylston\s+St\.?\s*162"]),
    dict(id="bos-40-broad", address="40 Broad St", city="Boston", area="Boston", type="business",
         occupant="W. N. Proctor Co. (Beaudet)", context="Shipping agent moving Zhu's books and equipment to China, 1947",
         notes="", patterns=[r"40\s+Broad", r"Broad\s+St\.?\s+Proctor"]),
    dict(id="bos-122-canal", address="122 Canal St", city="Boston", area="Boston", type="restaurant",
         occupant="The Original Oyster House", context="One of three Original Oyster House locations named in 1947",
         notes="", patterns=[r"122\s+Canal"]),
    dict(id="bos-160-charles", address="160 Charles St", city="Boston", area="Boston", type="business",
         occupant="Atomic Instrument Company", context="Representative company for a Geiger counter, 1947",
         notes="", patterns=[r"160\s+Charles"]),
    dict(id="bos-29-commonwealth", address="29 Commonwealth Ave", city="Boston", area="Boston", type="medical",
         occupant="Vernon W. Ryder", context="Dentist recommended by Dr. Walcott, 1947",
         notes="", patterns=[r"29\s+Commonwealth"]),
    dict(id="bos-374-commonwealth", address="374 Commonwealth Ave", city="Boston", area="Boston", type="institution",
         occupant="Harvard Club of Boston", context="Zhu attended a dinner and met President Conant here in 1947",
         notes="", patterns=[r"374\s+Commonwealth", r"Commonwealth\s+Ave\.?\s*374"]),
    dict(id="bos-330-dartmouth", address="330 Dartmouth St", city="Boston", area="Boston", type="medical",
         occupant="Greene Fetzhugh", context="One of three Boston doctors recommended to Zhu in 1947",
         notes="Diary prints '330 Dartmouth' without street type.", patterns=[r"330\s+Dartmouth"]),
    dict(id="bos-140-federal", address="140 Federal St", city="Boston", area="Boston", type="business",
         occupant="Lafayette", context="Zhu looked for radio equipment here in 1947",
         notes="", patterns=[r"140\s+Federal", r"Federal\s+St\.?\s*140"]),
    dict(id="bos-20-hudson", address="20 Hudson St", city="Boston", area="Boston", type="restaurant",
         occupant="Leo Yon", context="Chinese restaurant; Zhu dined here in 1947 (Boston Chinatown)",
         notes="", patterns=[r"Hudson\s+St\.?\s*20"]),
    dict(id="bos-264-huntington", address="264 Huntington Ave", city="Boston", area="Boston", type="business",
         occupant="Esquire Theater", context="Zhu went to the movies here in 1947",
         notes="", patterns=[r"264\s+Huntington", r"Huntington\s+Ave\.?\s*264"]),
    dict(id="bos-550-huntington", address="550 Huntington Ave", city="Boston", area="Boston", type="institution",
         occupant="Wentworth Institute", context="Zhu visited to learn about the institute in 1947",
         notes="", patterns=[r"550\s+Huntington", r"Huntington\s+Ave\.?\s*550"]),
    dict(id="bos-330-longwood", address="330 Longwood Ave", city="Boston", area="Boston", type="institution",
         occupant="Children's Hospital", context="Zhu visited 李廉敏 (Li Lien-min) here in 1947",
         notes="", patterns=[r"330\s+Longwood"]),
    dict(id="bos-177-marlborough", address="177 Marlborough St", city="Boston", area="Boston", type="institution",
         occupant="Chinese consulate (王恭守)", context="Zhu visited the consul in 1947",
         notes="Diary writes 'Malborough 街 177 号' (1947-05-03) alongside 'Marlborough St. 177' (1947-03-17). City of Boston Street Book lists 'Marlborough Street' (Back Bay/Roxbury public way, ZIP 02116); no Malborough Street.",
         location_basis="inferred",
         location_sources=[
             src("bos_streetbook", "Official City of Boston Street Book (March 2026) lists 'Marlborough Street, B.P., Rox., Public way, from 6 Arlington Street to 10 Charlesgate East' (ZIP 02116); no 'Malborough Street' entry."),
         ],
         patterns=[r"Marlborough\s+St\.?\s*177", r"Malborough\s*街\s*177"]),
    dict(id="bos-173-milk", address="173 Milk St", city="Boston", area="Boston", type="business",
         occupant="American Express", context="Zhu asked about shipping his belongings in 1947",
         notes="", patterns=[r"173\s+Milk", r"Milk\s+St\.?\s*173"]),
    dict(id="bos-116-newbury", address="116 Newbury St", city="Boston", area="Boston", type="business",
         occupant="Audio-Visual Corporation", context="Zhu asked about film projectors in 1947",
         notes="", patterns=[r"116\s+Newbury", r"Newbury\s+St\.?\s*116"]),
    dict(id="bos-2-park", address="2 Park St", city="Boston", area="Boston", type="business",
         occupant="De Wolfe & Fiske", context="Zhu bought books here in 1947",
         notes="", patterns=[r"Park\s+St\.?\s*二号", r"2\s+Park\s+St"]),
    dict(id="bos-10-park-square", address="10 Park Square", city="Boston", area="Boston", type="business",
         occupant="Rail ticket office", context="Zhu bought a ticket to Worcester here in 1947",
         notes="Diary 1947-03-13 (p. 395) says 'Park Square 十号' with no business or building name. Mapped to the Park Square area only (area-level precision), not to a specific building.",
         location_basis="inferred",
         location_sources=[
             src("blc_stables", "Boston Landmarks Commission study report describes the 'Park Square–Stuart Street Area' and the surrounding 'area known as Park Square' in downtown Boston; it does not identify any building at 10 Park Square, so the marker is area-level only."),
         ],
         patterns=[r"Park\s+Square\s*十号", r"10\s+Park\s+Square"]),
    dict(id="bos-25-shattuck", address="25 Shattuck St", city="Boston", area="Boston", type="residence",
         occupant="王雪华 (Wang Hsueh-Hwa)", context="Medical student; address in 1948 通讯录",
         notes="", patterns=[r"25\s+Shattuck"]),
    dict(id="bos-143-stuart", address="143 Stuart St", city="Boston", area="Boston", type="restaurant",
         occupant="The Original Oyster House", context="One of three Original Oyster House locations named in 1947",
         notes="", patterns=[r"143\s+Stuart"]),
    dict(id="bos-8-tyler", address="8 Tyler St", city="Boston", area="Boston", type="restaurant",
         occupant="醉香楼 (Zui Xiang Lou)", context="Boston Chinatown restaurant; Zhu dined here in 1947",
         notes="", patterns=[r"8\s+Tyler", r"Tyler\s+St\.?\s*[八8]", r"Tyler\s*[八8]\s*号"]),
    dict(id="bos-41-union", address="41 Union St", city="Boston", area="Boston", type="restaurant",
         occupant="The Original Oyster House", context="Zhu dined here with the Zhao family in 1947",
         notes="", patterns=[r"41\s+Union"]),
    dict(id="bos-85-washington", address="85 Washington St", city="Boston", area="Boston", type="business",
         occupant="Williams Book Store", context="Zhu bought Harvard Classics and other books here in 1947",
         notes="", query="85 Washington St, Boston, MA 02108, USA", patterns=[r"85\s+Washington"]),
    dict(id="bos-167-washington", address="167 Washington St", city="Boston", area="Boston", type="business",
         occupant="Radio Shack", context="Zhu bought a shortwave radio and transformer here in 1947",
         notes="", query="167 Washington St, Boston, MA 02108, USA",
         patterns=[r"167\s+Washington", r"Washington\s*(?:St\.?|街)?\s*167"]),
    dict(id="bos-329-washington", address="329 Washington St", city="Boston", area="Boston", type="business",
         occupant="Robinson Jewel Store", context="Zhu bought a Waltham pocket watch here in 1947",
         notes="", patterns=[r"Robinson[^。]{0,40}329", r"329\s*号[^。]{0,30}Robinson"]),

    # ---------------- Nearby suburbs (4) ----------------
    dict(id="sub-31-winthrop-brookline", address="31 Winthrop Road", city="Brookline", area="Nearby", type="residence",
         occupant="朱兰成", context="Zhu visited the Zhu Lancheng family in 1947",
         notes="Diary writes '31 Wintrop Road, Brookline' (1947-03-02) and 'Brookline, Winthrop St. 31号' (1947-03-08). The Brookline street is Winthrop Road: Brookline Historical Society lists the Holmes, Edwin B. House at 31–33 Winthrop Rd (1893).",
         location_basis="inferred",
         location_sources=[
             src("brookline_winthrop", "Brookline Historical Society's Winthrop Road page lists the Holmes, Edwin B. House at '31-33 Winthrop Rd' (1893, MACRIS BKL.714) and other Winthrop Road addresses, confirming the street is Winthrop Road, not Winthrop Street."),
         ],
         patterns=[r"31\s+Wintrop", r"Winthrop\s+St\.?\s*31"]),
    dict(id="sub-40-high-waltham", address="40 High St", city="Waltham", area="Nearby", type="residence",
         occupant="刘贻谨", context="Zhu dined at Liu Yijin's home in 1947",
         notes="", patterns=[r"Waltham\s+High\s+St\.?\s*40", r"High\s+St\.?\s*40"]),
    dict(id="sub-65-cedar-melrose", address="65 Cedar Ave", city="Melrose", area="Nearby", type="residence",
         occupant="Mr. and Mrs. Cowles", context="Zhu had tea with the Cowleses in 1947",
         notes="Diary 1947-04-13 (p. 418) records tea at Mr. & Mrs. Cowles, '65 Cedar Ave.', Melrose. House number not found: current City of Melrose assessor data returns Cedar North Park, Cedar South Park and Cedarwood Lane for 'Cedar' but no Cedar Avenue; the digitized 1940 Melrose directory likewise shows Cedar Park / South Cedar Park, no Cedar Avenue entries. Mapped at street level to the OSM 'Cedar Avenue' service road centroid; the exact historic location is unverified.",
         location_basis="inferred",
         location_sources=[
             src("melrose_assessor", "Current City of Melrose assessor property search for 'Cedar' returns Cedar North Park, Cedar South Park and Cedarwood Lane, but no Cedar Avenue and no 65 Cedar Ave; the exact house cannot be located."),
             src("melrose_1940", "Digitized 1940 Melrose city directory text shows Cedar Park and South Cedar Park only; no Cedar Avenue entries and no 65 Cedar Ave were found."),
         ],
         patterns=[r"65\s+Cedar"]),
    dict(id="sub-1793-canton-milton", address="1793 Canton Ave", city="Milton", area="Nearby", type="residence",
         occupant="Charles F. Brooks, Eleanor Brooks", context="Blue Hill Observatory director's home address, 1945 通讯录 and 1958 letter",
         notes="", patterns=[r"1793\s+Canton"]),
]

ENTRIES_OUT = ROOT / "data" / "entries.json"
VISITS_PATH = ROOT / "data" / "visits.json"

FIELDNAMES = [
    "id", "address", "city", "state", "area", "type", "occupant", "context", "notes",
    "location_basis", "location_sources_json",
    "geocode_query", "manual_lat", "manual_lon", "manual_label", "manual_precision",
    "latitude", "longitude", "geocode_label", "geocode_precision",
    "first_date", "last_date", "n_entries", "sources_json", "visits_json",
]

# ---------------------------------------------------------------------------
# Chicago citations (hard-coded per volume from Wenku's citation output).
#
# All volumes are cited as 《竺可桢全集》 / Zhu Kezhen quanji (Shanghai: Shanghai
# keji jiaoyu chubanshe). Diary-volume citations intentionally omit Wenku's
# ", entry for <date>" suffix.
# ---------------------------------------------------------------------------
PUBLISHER_PLACE = "Shanghai"
PUBLISHER_ROMAN = "Shanghai keji jiaoyu chubanshe"

# Volume -> publication year, from each source's edition note (Wenku).
VOLUME_YEARS = {
    1: "2004", 2: "2004", 3: "2004", 4: "2004", 5: "2005",
    6: "2005", 7: "2005", 8: "2006", 9: "2006", 10: "2006", 11: "2006",
    12: "2007", 13: "2007", 14: "2008", 15: None, 16: "2009", 17: "2009",
    18: "2010", 19: "2010", 20: "2011", 21: "2011",
    22: "2012", 23: "2013", 24: "2013",
}

# Two Works entries are cited in the dataset. Their Wenku Chicago citations
# are hard-coded here (Works chapter citations need title romanization).
WORKS_CITATIONS = {
    "dd1d6f04a6": "Zhu Kezhen 竺可桢, “Zhi Feiber shebei gongsi hangao [qing ba shebei fa wang Xianggang] 致 Feiber 设备公司函稿〔请把设备发往香港〕,” 1941年2月4日, in Zhu Kezhen quanji 竺可桢全集 (Shanghai: Shanghai keji jiaoyu chubanshe, 2013), 24:117.",
    "2509c7ae88": "Zhu Kezhen 竺可桢, “Zhi Zhao Yuanren han [jiesuan zhangmu] 致赵元任函〔结算账目〕,” 1949年2月10日, in Zhu Kezhen quanji 竺可桢全集 (Shanghai: Shanghai keji jiaoyu chubanshe, 2013), 24:487.",
}


def chicago_pages(pages: str) -> str:
    """Chicago 17, 9.61 page-range shortening (same as Wenku)."""
    def shorten(m):
        a, b = m.group(1), m.group(2)
        x, y = int(a), int(b)
        if y <= x or len(a) != len(b) or x < 100 or x % 100 == 0:
            return a + "–" + b
        common = 0
        for c, d in zip(a, b):
            if c != d:
                break
            common += 1
        keep = max(1 if x % 100 < 10 and x // 100 == y // 100 else 2, len(b) - common)
        if len(b) >= 4 and keep >= 3:
            keep = len(b)
        return a + "–" + b[-keep:]
    return re.sub(r"(\d+)[–-](\d+)", shorten, str(pages))


def page_range(ps, pe) -> str:
    if not ps:
        return ""
    if pe and str(pe) != str(ps):
        return chicago_pages(f"{ps}-{pe}")
    return str(ps)


def diary_citation(volume: int, ps, pe) -> str:
    """Chicago citation for a volume of 竺可桢全集 (diary volumes 6–21)."""
    year = VOLUME_YEARS.get(volume)
    year_txt = year if year else "n.d."
    imprint = f"{PUBLISHER_PLACE}: {PUBLISHER_ROMAN}, {year_txt}"
    pages = page_range(ps, pe)
    title = "Zhu Kezhen quanji 竺可桢全集"
    if pages:
        return f"{title} ({imprint}), {volume}:{pages}."
    return f"{title}, vol. {volume} ({imprint})."


def citation_for(series: str, volume: int, ps, pe, permalink: str) -> str:
    if series == "works":
        if permalink not in WORKS_CITATIONS:
            raise SystemExit(f"No hard-coded Chicago citation for Works entry {permalink}")
        return WORKS_CITATIONS[permalink]
    return diary_citation(volume, ps, pe)


def make_source_id(volume, printed, date, title, content) -> str:
    """Stable app-owned source ID (never exposes the internal corpus permalink)."""
    key = "\x1f".join([str(volume), str(printed), str(date), str(title), (content or "")[:300]])
    return "src-" + hashlib.sha1(key.encode("utf-8")).hexdigest()[:10]


def main() -> None:
    conn = sqlite3.connect(CORPUS)
    entries_by_series = {}
    for slug in ("zhu-kezhen-riji", "zhu-kezhen"):
        entries_by_series[slug] = conn.execute(
            """select e.date_iso, e.date_original, e.title, e.permalink,
                      e.printed_start, e.printed_end, e.content, e.footnotes,
                      s.volume_number
               from entries e join sources s on e.source_id = s.id
               join figures f on s.figure_id = f.id
               where f.slug = ?
               order by e.date_iso, e.entry_order""", (slug,)
        ).fetchall()

    visits = json.loads(VISITS_PATH.read_text(encoding="utf-8")) if VISITS_PATH.exists() else {}
    out_rows = []
    missing = []
    entries_bundle = {}
    source_ids = {}
    for spec in ROWS:
        pats = [re.compile(p) for p in spec["patterns"]]
        series = spec.get("series", "diary")
        slug = "zhu-kezhen" if series == "works" else "zhu-kezhen-riji"
        matches = []
        for date_iso, date_original, title, permalink, ps, pe, content, footnotes, volume in entries_by_series[slug]:
            if any(p.search(content) for p in pats):
                citation = citation_for(series, volume, ps, pe, permalink)
                printed = page_range(ps, pe)
                sid = make_source_id(volume, printed, date_iso or title, title, content)
                if sid in source_ids and source_ids[sid] != permalink:
                    raise SystemExit(f"Source ID collision for {sid}")
                source_ids[sid] = permalink
                matches.append({
                    "id": sid,
                    "date": date_iso or title,
                    "title": title,
                    "printed": printed,
                    "citation": citation,
                })
                if sid not in entries_bundle:
                    try:
                        fns = json.loads(footnotes) if footnotes else []
                    except Exception:
                        fns = []
                    entries_bundle[sid] = {
                        "title": title,
                        "date": date_original or date_iso or title,
                        "printed": printed,
                        "volume": volume,
                        "citation": citation,
                        "content": content,
                        "footnotes": fns,
                    }
        if not matches:
            missing.append(spec["id"])
        dates = [m["date"] for m in matches]
        row = dict(spec)
        row.pop("patterns")
        row.pop("query", None)
        row.pop("series", None)
        manual = row.pop("manual", {}) or {}
        location_sources = row.pop("location_sources", []) or []
        location_basis = row.get("location_basis", "direct")
        if location_basis not in ("direct", "inferred"):
            raise SystemExit(f"Bad location_basis for {spec['id']}: {location_basis}")
        if location_basis == "direct" and location_sources:
            raise SystemExit(f"Direct row {spec['id']} should not carry inferred-location sources")
        row.update({
            "state": "MA",
            "location_basis": location_basis,
            "location_sources_json": json.dumps(location_sources, ensure_ascii=False),
            "geocode_query": spec.get("query", f"{spec['address']}, {spec['city']}, MA, USA"),
            "manual_lat": manual.get("lat", ""), "manual_lon": manual.get("lon", ""),
            "manual_label": manual.get("label", ""), "manual_precision": manual.get("precision", ""),
            "latitude": "", "longitude": "", "geocode_label": "", "geocode_precision": "",
            "first_date": dates[0] if dates else "",
            "last_date": dates[-1] if dates else "",
            "n_entries": len(matches),
            "sources_json": json.dumps(matches, ensure_ascii=False),
            "visits_json": json.dumps(visits.get(spec["id"], {}), ensure_ascii=False),
        })
        out_rows.append(row)

    if missing:
        raise SystemExit(f"No corpus matches for: {missing}")

    missing_visits = [r["id"] for r in out_rows if not r.get("visits_json") or r["visits_json"] == "{}"]
    if missing_visits:
        raise SystemExit(f"Missing curated visit data for: {missing_visits}")

    public_blob = json.dumps(out_rows, ensure_ascii=False) + json.dumps(entries_bundle, ensure_ascii=False)
    if re.search(r"permalink", public_blob, re.I):
        raise SystemExit("Internal Wenku permalink leaked into public dataset output")

    OUT.parent.mkdir(parents=True, exist_ok=True)
    with OUT.open("w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=FIELDNAMES)
        w.writeheader()
        w.writerows(out_rows)

    # Full-text reader data, embedded into the app at build time.
    ENTRIES_OUT.write_text(json.dumps(entries_bundle, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(f"wrote {OUT} ({len(out_rows)} addresses)")
    print(f"wrote {ENTRIES_OUT} ({len(entries_bundle)} unique entries)")
    counts = {}
    for r in out_rows:
        counts[(r["area"], r["type"])] = counts.get((r["area"], r["type"]), 0) + 1
    for k in sorted(counts):
        print(f"  {k[0]:10} {k[1]:12} {counts[k]}")


if __name__ == "__main__":
    main()
