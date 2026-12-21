from pathlib import Path
import sys
s=Path(sys.argv[1]).read_text()
old=""" bump(totals,'curves',b.counts.curves??0);
 bump(totals,'qualified',b.associations.length);
 if(b.counts.curves)"""
assert s.count(old)==1
print(s.replace(old,""" bump(totals,'surfaces',b.rows.length??0);
 bump(totals,'qualified',b.rows.length);
 if(b.rows.length)"""))
