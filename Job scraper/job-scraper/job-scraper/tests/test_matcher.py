"""tests/test_matcher.py — Unit tests for job matcher."""

import unittest
from utils.matcher import Job, JobMatcher


class TestJobMatcher(unittest.TestCase):

    def setUp(self):
        self.matcher = JobMatcher()

    def _make_job(self, title="Java Developer", description="", company="Acme", location="Remote"):
        return Job(
            title=title,
            company=company,
            location=location,
            url="https://example.com/job/1",
            description=description,
            source="test",
        )

    def test_title_match_boosts_score(self):
        job = self._make_job(title="Senior Java Developer")
        scored = self.matcher.score(job)
        self.assertGreater(scored.score, 0)
        self.assertTrue(any("title" in kw for kw in scored.matched_keywords))

    def test_preferred_keywords_increase_score(self):
        job = self._make_job(description="Spring Boot microservices REST API Kafka AWS React")
        scored = self.matcher.score(job)
        self.assertGreater(scored.score, 30)

    def test_negative_keywords_penalize_score(self):
        job_clean = self._make_job(description="Java Spring Boot microservices")
        job_negative = self._make_job(description="Java Spring Boot microservices 15+ years clearance required")
        score_clean = self.matcher.score(job_clean).score
        score_negative = self.matcher.score(job_negative).score
        self.assertGreater(score_clean, score_negative)

    def test_score_capped_at_100(self):
        job = self._make_job(
            title="Java Full Stack Developer",
            description="Java Spring Boot Kafka React AWS Docker Kubernetes GraphQL REST API Microservices Angular TypeScript remote contract C2C",
            location="Remote"
        )
        scored = self.matcher.score(job)
        self.assertLessEqual(scored.score, 100)

    def test_score_never_negative(self):
        job = self._make_job(
            title="PHP Ruby Rails Developer",
            description="PHP Ruby Rails Cobol Mainframe 15+ years clearance required"
        )
        scored = self.matcher.score(job)
        self.assertGreaterEqual(scored.score, 0)

    def test_filter_removes_low_score_jobs(self):
        jobs = [
            self._make_job(title="Java Developer", description="Java Spring Boot Kafka"),
            self._make_job(title="PHP Developer", description="PHP Laravel MySQL Wordpress"),
        ]
        passed = self.matcher.filter(jobs)
        titles = [j.title for j in passed]
        self.assertIn("Java Developer", titles)

    def test_filter_sorts_by_score_desc(self):
        jobs = [
            self._make_job(title="Java Developer", description="Java Spring Boot"),
            self._make_job(title="Senior Java Full Stack", description="Java Spring Boot Kafka React AWS Docker Kubernetes"),
        ]
        passed = self.matcher.filter(jobs)
        if len(passed) > 1:
            self.assertGreaterEqual(passed[0].score, passed[1].score)

    def test_uid_is_deterministic(self):
        job1 = self._make_job(title="Java Dev", company="Acme", location="Remote")
        job2 = self._make_job(title="Java Dev", company="Acme", location="Remote")
        self.assertEqual(job1.uid, job2.uid)

    def test_different_jobs_have_different_uids(self):
        job1 = self._make_job(title="Java Dev", company="Acme")
        job2 = self._make_job(title="Python Dev", company="Beta")
        self.assertNotEqual(job1.uid, job2.uid)


if __name__ == "__main__":
    unittest.main()
