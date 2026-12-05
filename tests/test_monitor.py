import unittest
from datetime import datetime
from market_sessions import completed_session
from refresh_evidence import extract_html,INDEX

class MarketSessions(unittest.TestCase):
 def check(self, stamp, date):
  self.assertEqual(completed_session(datetime.fromisoformat(stamp))[0], date)
 def test_ordinary_close(self):
  self.check("2026-12-04T22:30:00+01:00","2026-12-04")
  self.check("2026-12-04T21:59:00+01:00","2026-12-03")
 def test_weekend_and_holiday(self):
  self.check("2026-12-05T22:30:00+01:00","2026-12-04")
  self.check("2026-12-25T22:30:00+01:00","2026-12-24")
 def test_early_close(self):
  self.check("2026-11-27T18:59:00+01:00","2026-11-25")
  self.check("2026-11-27T19:30:00+01:00","2026-11-27")
 def test_dst_mismatch(self):
  self.check("2026-03-16T21:30:00+01:00","2026-03-16")

class FlowParser(unittest.TestCase):
 sample="""<article><p>Here are the daily ETF fund flows for Tuesday, December 1, 2026.</p>
 <table><thead><tr><th>Ticker</th><th>AUM ($, mm)</th><th>Net Flows ($, mm)</th></tr></thead>
 <tr><td>SOXX</td><td>37416.44</td><td>−606.72</td></tr>
 <tr><td>SMH</td><td>59834.61</td><td>(291.68)</td></tr>
 <tr><td>SOXL</td><td>1234</td><td>-88</td></tr></table></article>"""
 def test_explicit_report_date_and_flow_column(self):
  rows=extract_html(self.sample,INDEX)
  self.assertEqual([(r['date'],r['ticker'],r['usd_m']) for r in rows],[('2026-12-01','SOXX',-606.72),('2026-12-01','SMH',-291.68)])
 def test_missing_date_or_units(self):
  self.assertEqual(extract_html(self.sample.replace('fund flows for','published'),INDEX),[])
  self.assertEqual(extract_html(self.sample.replace('Net Flows ($, mm)','Net Flows'),INDEX),[])
 def test_missing_distinct_from_zero(self):
  rows=extract_html(self.sample.replace('−606.72','—').replace('(291.68)','0'),INDEX)
  self.assertEqual([(r['ticker'],r['usd_m']) for r in rows],[('SMH',0)])
 def test_conflicting_rows_fail_closed(self):
  html=self.sample.replace('</table>','<tr><td>SOXX</td><td>1</td><td>-999</td></tr></table>')
  self.assertEqual([r['ticker'] for r in extract_html(html,INDEX)],['SMH'])

if __name__=='__main__':unittest.main()
