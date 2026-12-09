import unittest

from paper_search.venues import matches_venue, normalize_venue


class VenueTests(unittest.TestCase):
    def test_main_conferences_and_proceedings(self):
        examples = {
            "ACL": [
                "ACL'24",
                "Proceedings of the 62nd Annual Meeting of the Association for "
                "Computational Linguistics (Volume 1: Long Papers)",
                "Annual Meeting of the Association for Computational Linguistics (ACL)",
                "ACL 2023 (Volume 2: Short Papers)",
            ],
            "ICML": [
                "Proceedings of the 40th International Conference on Machine Learning",
                "Forty-first International Conference on Machine Learning (ICML 2024)",
            ],
            "NeurIPS": [
                "NIPS 2017",
                "Advances in Neural Information Processing Systems 36 (NeurIPS 2023)",
                "The Thirty-Ninth Annual Conference on Neural Information Processing Systems",
                "Neural Information Processing Systems",
            ],
            "CVPR": [
                "2024 IEEE/CVF Conference on Computer Vision and Pattern Recognition (CVPR)",
                "Proceedings of the IEEE Conference on Computer Vision and Pattern Recognition",
                "computer vision and pattern recognition",
            ],
        }
        for target, labels in examples.items():
            for label in labels:
                with self.subTest(label=label):
                    self.assertEqual(normalize_venue(label), target)
                    self.assertTrue(matches_venue(target.lower(), label))
                    self.assertTrue(matches_venue(label, target))

    def test_avoid_weak_or_contradictory_evidence(self):
        for target, label in [
            ("ACL", "Findings of the Association for Computational Linguistics: ACL 2024"),
            ("ACL", "NAACL 2023"),
            ("ACL", "EACL"),
            ("ACL", "Association for Computational Linguistics"),
            ("ACL", "ACL 2024 Student Research Workshop"),
            ("ACL", "ACL 2024 System Demonstrations"),
            ("ICML", "Proceedings of Machine Learning Research"),
            ("ICML", "ICML 2024 Workshop on Foundation Models"),
            ("ICML", "NeurIPS"),
            ("NeurIPS", "Workshop at NIPS 2017"),
            ("NeurIPS", "Under review at NeurIPS 2025"),
            ("CVPR", "2023 IEEE/CVF Conference on Computer Vision and Pattern Recognition Workshops (CVPRW)"),
            ("CVPR", "CVPRW"),
            ("ACL", " "),
        ]:
            with self.subTest(target=target, label=label):
                self.assertFalse(matches_venue(target, label))

    def test_unknown_venue_and_empty_filter(self):
        self.assertTrue(matches_venue("", ""))
        self.assertTrue(matches_venue("   ", "ICML"))
        self.assertTrue(matches_venue("  EMNLP   2024", "emnlp 2024"))
        self.assertFalse(matches_venue("EMNLP", "EMNLP 2024"))
        self.assertEqual(normalize_venue("  New   Venue  "), "New Venue")


if __name__ == "__main__":
    unittest.main()
