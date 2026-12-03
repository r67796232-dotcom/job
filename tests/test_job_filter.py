import unittest

from job_filter import is_it, job_category


class JobFilterTests(unittest.TestCase):
    def test_keeps_specific_technology_roles(self):
        job = {"title": "Senior DevOps Engineer"}
        self.assertTrue(is_it(job))
        self.assertEqual(job_category(job), "DevOps & Cloud")

    def test_keeps_generic_engineer_when_source_category_is_software(self):
        job = {"title": "Senior Engineer", "category": "Software Development"}
        self.assertTrue(is_it(job))

    def test_rejects_unrelated_title_even_if_description_mentions_it_terms(self):
        job = {
            "title": "Senior Talent Attraction Specialist",
            "category": "Talent",
            "description": "We use software, Python, cloud services and UI tools.",
        }
        self.assertFalse(is_it(job))

    def test_rejects_non_technology_engineering_roles(self):
        job = {"title": "Turbomachinery Engineer", "category": "Engineering"}
        self.assertFalse(is_it(job))

    def test_rejects_general_data_business_titles(self):
        job = {"title": "SVP, Data Solutions, UK", "category": "Business"}
        self.assertFalse(is_it(job))


if __name__ == "__main__":
    unittest.main()
