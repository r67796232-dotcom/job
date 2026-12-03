import unittest

from job_locations import all_country_names, country_for_job


class JobLocationTests(unittest.TestCase):
    def test_country_list_contains_all_iso_entries(self):
        names = all_country_names()
        self.assertIn("India", names)
        self.assertGreater(len(names), 200)
        self.assertEqual(names, sorted(names, key=str.casefold))

    def test_reads_explicit_country_from_location(self):
        self.assertEqual(
            country_for_job({"location": "Paris, Île-de-France, France"}),
            "France",
        )

    def test_maps_city_to_country_when_country_is_omitted(self):
        self.assertEqual(country_for_job({"location": "London"}), "United Kingdom")
        self.assertEqual(country_for_job({"location": "Zürich"}), "Switzerland")

    def test_uses_job_url_country_domain_as_a_fallback(self):
        job = {
            "location": "Unknown City",
            "url": "https://example.co.uk/jobs/role",
        }
        self.assertEqual(country_for_job(job), "United Kingdom")

    def test_keeps_remote_regions_separate_from_countries(self):
        self.assertEqual(
            country_for_job({"location": "Remote (Europe)"}),
            "Europe (remote)",
        )
        self.assertEqual(
            country_for_job({"location": "Remote job"}),
            "Remote (country not specified)",
        )

    def test_marks_unavailable_locations_instead_of_guessing(self):
        self.assertEqual(
            country_for_job({"location": "Not specified"}),
            "Location not specified",
        )


if __name__ == "__main__":
    unittest.main()
