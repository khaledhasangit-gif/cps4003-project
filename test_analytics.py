import unittest
from app.analytics import unique_counts, top10_by_score

class TestAnalytics(unittest.TestCase):
    def test_unique_counts(self):
        videos = [
            {"video_id":"1","channel_title":"A","category_id":1,"views":10,"likes":1,"dislikes":0,"comment_count":0},
            {"video_id":"1","channel_title":"A","category_id":1,"views":20,"likes":2,"dislikes":0,"comment_count":1},
            {"video_id":"2","channel_title":"B","category_id":2,"views":5,"likes":0,"dislikes":0,"comment_count":0},
        ]
        stats = unique_counts(videos)
        self.assertEqual(stats["unique_videos"], 2)
        self.assertEqual(stats["unique_channels"], 2)

    def test_top10_unique(self):
        videos = []
        for i in range(20):
            videos.append({"video_id":str(i//2), "title":f"t{i}", "channel_title":"A", "category_id":1,
                           "views":i, "likes":i, "dislikes":0, "comment_count":i})
        top = top10_by_score(videos)
        # unique video_id so should be <= 10 but duplicates removed
        self.assertLessEqual(len(top), 10)

if __name__ == "__main__":
    unittest.main()
