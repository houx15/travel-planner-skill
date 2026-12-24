import unittest
from io import BytesIO
from zipfile import ZipFile
from pathlib import Path
from datetime import date
import sys

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'travel-planner/scripts'))
from departures import trips, display


class Rail(unittest.TestCase):
    def test_exception_overnight_and_no_boarding(self):
        with ZipFile(BytesIO(),'w') as f:
            f.writestr('calendar.txt','service_id,start_date,end_date,friday,saturday\nbase,20260101,20270101,1,1')
            f.writestr('calendar_dates.txt','service_id,date,exception_type\nbase,20260103,2\nextra,20260103,1')
            f.writestr('stops.txt','stop_id,parent_station\na1,A')
            f.writestr('trips.txt','trip_id,route_id,service_id\nx,R,base\ny,R,extra\nz,R,base\nn,R,extra')
            rows=['trip_id,stop_id,stop_sequence,departure_time,arrival_time,pickup_type,drop_off_type']
            for tid,hour in [('x',13),('y',14),('z',25),('n',15)]:
                rows.append(f'{tid},a1,1,{hour}:00:00,,{int(tid=="n")},0')
                rows.append(f'{tid},B,2,,{hour}:30:00,0,0')
            f.writestr('stop_times.txt','\n'.join(rows))
            self.assertEqual([(display(a),tid) for a,b,tid,*_ in sorted(trips(f,date(2026,1,3),'A','B'))],
                             [('01:00:00','z'),('14:00:00','y')])
