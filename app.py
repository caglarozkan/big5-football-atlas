"""Birlesik dashboard: uc part ve ayri Machine Learning bolumu."""
from common import launch
from part1 import PAGES as PART1
from part2 import PAGES as PART2
from part3 import PAGES as PART3
from ml_charts import PAGES as ML
PAGES=PART1+PART2+PART3+ML
if __name__=='__main__':launch(__file__,PAGES)
