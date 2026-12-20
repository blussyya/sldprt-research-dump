"""Audit the classified ranges through EXP-1702."""
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

BASE = Path(__file__).absolute().parent.parent
sys.path.insert(0, str(BASE/'EXP200'))
from extend import checked, merge, read

sys.path.insert(0,str(BASE/'EXP380'))
from lookup_atlas import ATLAS_DELTAS as EARLIER, labelled_unknown

ATLAS_DELTAS = (*EARLIER, 387, 391, 396, 398, 401, 410, 418, 425, 431, 445, 459, 466, 468, 470, 472, 475, 477, 479, 482, 484, 487, 490, 494, 496, 498, 500, 502, 504, 506, 509, 511, 513, 515, 517, 520, 523, 525, 529, 531, 536, 539, 541, 543, 545, 547, 549, 552, 554, 561, 563, 565, 568, 571, 574, 576, 579, 581, 583, 586, 588, 590, 592, 595, 597, 599, 601, 603, 605, 607, 609, 611, 613, 615, 617, 619, 621, 623, 625, 627, 629, 631, 634, 637, 640, 643, 645, 648, 651, 653, 656, 662, 669, 676, 678, 680, 682, 693, 697, 699, 701, 706, 708, 710, 715, 728, 735, 740, 741, 742, 743, 744, 745, 746, 747, 748, 749, 751, 752, 753, 754, 760, 763, 764, 769, 770, 771, 772, 773, 774, 775, 776, 777, 778, 779, 780, 781, 782, 783, 784, 785, 786, 787, 788, 789, 790, 791, 792, 793, 795, 796, 799, 800, 801, 802, 804, 805, 806, 809, 810, 811, 812, 813, 814, 815, 821, 822, 823, 824, 825, 826, 828, 829, 830, 831, 832, 833, 836, 837, 838, 839, 840, 841, 842, 843, 844, 845, 846, 848, 849, 850, 851, 853, 854, 856, 858, 859, 861, 862, 863, 864, 865, 866, 868, 871, 872, 873, 875, 876, 879, 883, 884, 885, 886, 889, 890, 891, 892, 893, 894, 895, 896, 897, 898, 899, 900, 901, 902, 904, 906, 908, 909, 911, 912, 913, 916, 918, 919, 920, 921, 924, 925, 926, 932, 939, 945, 950, 956, 962, 965, 967, 970, 974, 979, 982, 984, 987, 998, 1003, 1009, 1011, 1016, 1019, 1021, 1023, 1027, 1030, 1033, 1036, 1038, 1042, 1044, 1056, 1062, 1066, 1070, 1073, 1076, 1077, 1079, 1081, 1091, 1102, 1106, 1111, 1114, 1118, 1121, 1122, 1123, 1124, 1125, 1126, 1127, 1129, 1130, 1132, 1137, 1147, 1148, 1149, 1150, 1151, 1152, 1157, 1160, 1161, 1163, 1165, 1166, 1167, 1168, 1170, 1171, 1172, 1178, 1179, 1180, 1187, 1188, 1189, 1190, 1191, 1192, 1193, 1194, 1195, 1196, 1197, 1200, 1201, 1202, 1208, 1209, 1211, 1215, 1217, 1219, 1220, 1221, 1222, 1224, 1225, 1226, 1227, 1228, 1229, 1230, 1231, 1232, 1233, 1235, 1236, 1237, 1238, 1239, 1240, 1241, 1243, 1244, 1245, 1247, 1249, 1251, 1253, 1254, 1255, 1257, 1258, 1260, 1262, 1263, 1264, 1265, 1267, 1268, 1269, 1271, 1273, 1274, 1276, 1277, 1279, 1281, 1282, 1283, 1285, 1286, 1287, 1289, 1290, 1291, 1293, 1296, 1298, 1301, 1304, 1305, 1446, 1449, 1451, 1452, 1459, 1465, 1469, 1475, 1480, 1481, 1482, 1486, 1489, 1494, 1495, 1498, 1499, 1501, 1505, 1517, 1518, 1519, 1524, 1525, 1527, 1531, 1533, 1535, 1538, 1539, 1543, 1545, 1549, 1550, 1553, 1554, 1555, 1557, 1564, 1569, 1570, 1574, 1580, 1585, 1586, 1593, 1594, 1598, 1599, 1603, 1604, 1606, 1609, 1612, 1614, 1620, 1623, 1624, 1625, 1629, 1630, 1635, 1641, 1645, 1651, 1655, 1656, 1657, 1661, 1667, 1669, 1671, 1674, 1675, 1676, 1683, 1682, 1684, 1692, 1702)


def main():
    files = read(186, 'atlas')
    ledger = {(d, i): rows for d, i, rows in read(186, 'ledger')}
    deltas = [{(d, i, j): rows for d, i, j, rows in checked(n, 'delta')}
              for n in ATLAS_DELTAS]
    by_version = defaultdict(Counter)
    by_family = defaultdict(lambda: defaultdict(Counter))
    labels = defaultdict(Counter)
    downstream = Counter()

    def count(code, family, scale, rows, expected):
        r = by_version[code]
        r[scale+'Count'] += 1
        r[scale+'Bytes'] += expected
        p = 0
        has_gap = False
        for a, z, label, *_ in rows:
            assert a == p < z <= expected
            p = z
            n = z - a
            if label == 'outside':
                r[scale+'Outside'] += n
                r[scale+'GapCount'] += 1
                by_family[code][scale][family] += n
                has_gap = True
            elif labelled_unknown(label):
                r[scale+'ExplicitUnknown'] += n
            if scale=='extracted' and family=='Config-N-DownstreamIdData':
                downstream['bytes'] += n
                downstream['outside'] += n*(label=='outside')
                downstream['explicitUnknown'] += n*labelled_unknown(label)
            labels[scale][label] += n
        r[scale+'WithGaps'] += has_gap
        assert p == expected

    def layer(sha, i, j, start, size):
        key = (sha[:8], i, j)
        for delta in deltas:
            patch = delta.pop(key, None)
            if patch:
                start = merge(start, patch, size)
        return start

    for sha, (code, container, size, physical, streams) in files.items():
        count(code, container, 'physical', physical, size)
        for i, (kind, n, parts) in enumerate(streams):
            prior = ledger.pop((sha[:8], i))
            count(code, kind, 'extracted', layer(sha, i, None, prior, n), n)
            for j, part in enumerate(parts):
                size = part[4]
                count(code, kind, 'expanded', layer(sha, i, j, part[-1], size), size)
    assert not ledger and all(not delta for delta in deltas)
    totals = sum(by_version.values(), Counter())
    assert totals['physicalCount'] == len(files)
    for scale, values in labels.items():
        assert sum(values.values()) == totals[scale+'Bytes']
    status = json.loads(Path(__file__).with_name('counts.json').read_text())
    for scale in ('extracted', 'expanded'):
        assert totals[scale+'Outside'] == status['remainingBytes'][scale]
        assert totals[scale+"ExplicitUnknown"] == status[scale+"ExplicitUnknown"]
        assert sum(sum(x[scale].values()) for x in by_family.values()) == totals[scale+'Outside']
    assert sum(r['extracted']['Config-N-ResolvedFeatures'] for r in by_family.values()) == status['remainingResolvedFeatures']
    assert sum(r['extracted']['CMgr'] for r in by_family.values()) == status['remainingCMgr']
    assert sum(r['extracted']['Header2'] for r in by_family.values()) == status['remainingHeader2']
    assert sum(r['extracted']['Config-N-ModelHeader'] for r in by_family.values()) == status['remainingConfigModelHeader']
    assert sum(r['extracted']['VisualStates'] for r in by_family.values()) == status['remainingVisualStates']
    assert sum(r['extracted']['Config0-Schema1'] for r in by_family.values()) == status['remainingSwiftSchema']
    assert downstream['outside'] == status['remainingDownstreamIdData']
    assert sum(r['extracted']['OleItems'] for r in by_family.values()) == status['remainingOleItems']
    assert sum(r['extracted']['CnfgObjs'] for r in by_family.values()) == status['remainingCnfgObjs']
    assert sum(r["extracted"]["ModelStamps"] for r in by_family.values()) == status["remainingModelStamps"]
    assert sum(r['extracted']['Definition'] for r in by_family.values()) == status['remainingDefinition']
    assert sum(r['extracted']['MATERIALTREE'] for r in by_family.values()) == status['remainingMATERIALTREE']
    assert sum(r['extracted']['MBLinkData'] for r in by_family.values()) == status['remainingMBLinkData']
    assert sum(r['extracted']['Config-N'] for r in by_family.values()) == status['remainingConfigN']
    assert sum(r['extracted']['GSSLMachineWorks'] for r in by_family.values()) == status['remainingCAMStream']
    assert sum(r["extracted"]["DisplayLists"] for r in by_family.values()) == status["remainingDisplayLists"]
    assert sum(r["expanded"]["DisplayLists__Zip"]+r["expanded"]["DisplayLists__ZLB"] for r in by_family.values()) == status["remainingExpandedDisplayLists"]
    assert sum(r["expanded"]["VisualStates__ZLB"] for r in by_family.values()) == status["remainingExpandedVisualStates"]
    print(json.dumps(dict(totals=totals, downstream=downstream, versions=by_version, residualByFamily=by_family,
                          labels=labels), sort_keys=True, indent=2))


if __name__ == '__main__':
    main()
