import unittest
from activity import decide

class ActivityTest(unittest.TestCase):
    def test_decisions(self):
        for platform,activity,minutes,goal,worker,over,high,expected in [
            ('Instagram','Feed / Reels / Explore',5,'unknown',False,False,True,'risk'),
            ('Instagram','Feed / Reels / Explore',5,'unknown',True,False,True,'observe'),
            ('TikTok','For You',5,'unknown',False,False,False,'check'),
            ('TikTok','TikTok Shop',15,'unknown',False,False,True,'check'),
            ('YouTube','Kelas / tutorial',240,'aligned',False,False,True,'continue'),
            ('YouTube','Shorts',10,'unknown',False,False,True,'risk'),
            ('Facebook','Marketplace',75,'aligned',True,True,True,'limit'),
            ('Facebook','Marketplace',75,'aligned',False,False,True,'continue'),
            ('YouTube','Shorts',1,'lost',False,False,False,'confirmed')]:
            with self.subTest(platform=platform,expected=expected):
                d=dict(platform=platform,activity=activity,duration=minutes,intent=goal,
                       profile='worker' if worker else 'student',unplanned=True,speed=25)
                r=decide(d,dict(limit_reached=over,remind=high,followup=30))
                self.assertEqual(r['action'],expected)
                self.assertEqual(r['remind'],expected in ('limit','risk','confirmed'))
