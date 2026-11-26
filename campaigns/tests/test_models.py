from django.contrib.admin import site
from django.test import TestCase

from campaigns.admin import CampaignAdmin
from campaigns.models import Campaign
from skills.models import Skill


class TestCampaignModelMethods(TestCase):
    def test_get_pipe_separated_as_array_empty(self):
        campaign = Campaign.objects.create(
            metabase_qid="Q1001",
        )
        self.assertEqual(campaign.get_pipe_separated_as_array("org_qids"), [])

    def test_get_all_arrays(self):
        campaign = Campaign.objects.create(
            metabase_qid="Q1001",
            org_qids="Q1|Q2",
            location_qids="Q3",
            language_qids="Q4|Q5|Q6",
            skill_wikidata_qids="Q10|Q20",
        )

        def array(field):
            return campaign.get_pipe_separated_as_array(field)

        self.assertEqual(array("org_qids"), ["Q1", "Q2"])
        self.assertEqual(array("location_qids"), ["Q3"])
        self.assertEqual(array("language_qids"), ["Q4", "Q5", "Q6"])
        self.assertEqual(array("skill_wikidata_qids"), ["Q10", "Q20"])

    def test_str_method(self):
        campaign = Campaign.objects.create(metabase_qid="Q12345")
        self.assertEqual(str(campaign), "Q12345")


class TestCampaignModelSyncSkills(TestCase):
    def setUp(self):
        self.skill1 = Skill.objects.create(skill_wikidata_item="Q10001")
        self.skill2 = Skill.objects.create(skill_wikidata_item="Q10002")
        self.skill3 = Skill.objects.create(skill_wikidata_item="Q10003")

    def test_sync_skills_all_valid(self):
        campaign = Campaign.objects.create(metabase_qid="Q5001")
        synced = campaign.sync_skills(f"{self.skill1.skill_wikidata_item}|{self.skill2.skill_wikidata_item}")
        self.assertEqual(synced, [self.skill1.id, self.skill2.id])
        self.assertEqual(campaign.skills.count(), 2)
        self.assertIn(self.skill1, campaign.skills.all())
        self.assertIn(self.skill2, campaign.skills.all())

    def test_sync_skills_some_missing(self):
        campaign = Campaign.objects.create(metabase_qid="Q5002")
        synced = campaign.sync_skills(f"{self.skill1.skill_wikidata_item}|Q99999|{self.skill2.skill_wikidata_item}")
        self.assertEqual(synced, [self.skill1.id, self.skill2.id])
        self.assertEqual(campaign.skills.count(), 2)
        self.assertIn(self.skill1, campaign.skills.all())
        self.assertIn(self.skill2, campaign.skills.all())

    def test_sync_skills_invalid_format(self):
        campaign = Campaign.objects.create(metabase_qid="Q5003")
        synced = campaign.sync_skills(f"{self.skill1.skill_wikidata_item}|invalid|{self.skill2.skill_wikidata_item}")
        self.assertEqual(synced, [self.skill1.id, self.skill2.id])
        self.assertEqual(campaign.skills.count(), 2)

    def test_sync_skills_empty_string(self):
        campaign = Campaign.objects.create(metabase_qid="Q5004")
        campaign.skills.add(self.skill1, self.skill2)
        synced = campaign.sync_skills("")
        self.assertEqual(synced, [])
        self.assertEqual(campaign.skills.count(), 0)

    def test_sync_skills_none(self):
        campaign = Campaign.objects.create(metabase_qid="Q5005")
        campaign.skills.add(self.skill1)
        synced = campaign.sync_skills(None)
        self.assertEqual(synced, [])
        self.assertEqual(campaign.skills.count(), 0)

    def test_sync_skills_all_missing(self):
        campaign = Campaign.objects.create(metabase_qid="Q5006")
        synced = campaign.sync_skills("Q99999|Q88888")
        self.assertEqual(synced, [])
        self.assertEqual(campaign.skills.count(), 0)

    def test_sync_skills_replaces_existing(self):
        campaign = Campaign.objects.create(metabase_qid="Q5007")
        campaign.skills.add(self.skill1, self.skill2)
        synced = campaign.sync_skills(self.skill3.skill_wikidata_item)
        self.assertEqual(synced, [self.skill3.id])
        self.assertEqual(campaign.skills.count(), 1)
        self.assertIn(self.skill3, campaign.skills.all())
        self.assertNotIn(self.skill1, campaign.skills.all())
        self.assertNotIn(self.skill2, campaign.skills.all())


class TestCampaignAdmin(TestCase):
    def test_skills_count(self):
        campaign = Campaign.objects.create(metabase_qid="Q9999")
        campaign_admin = CampaignAdmin(Campaign, site)
        self.assertEqual(campaign_admin.skills_count(campaign), 0)
        skill = Skill.objects.create(skill_wikidata_item="Q10001")
        campaign.skills.add(skill)
        self.assertEqual(campaign_admin.skills_count(campaign), 1)
