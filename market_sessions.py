"""Regular XNYS sessions, including holidays and early closures."""
from datetime import timedelta
import exchange_calendars as xcals
import pandas as pd

def completed_session(now, delay_minutes=20):
    if now.utcoffset() is None:
        raise ValueError("Timezone-aware time required")
    cal=xcals.get_calendar("XNYS")
    end=pd.Timestamp(now).tz_convert("America/New_York").date()
    sessions=cal.sessions_in_range(pd.Timestamp(end-timedelta(days=15)),pd.Timestamp(end))
    for label in reversed(sessions):
        close=cal.session_close(label)
        if close+pd.Timedelta(minutes=delay_minutes)<=pd.Timestamp(now):
            return label.date().isoformat(),close.to_pydatetime()
    raise ValueError("Could not locate latest completed XNYS session")
