from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse

from .models import Choice, Course, Enrollment, Question, Submission


class ExamTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user('learner', password='pw', first_name='Test')
        self.course = Course.objects.create(name='Django', description='d')
        self.right, self.wrong = [], []
        for i in range(2):
            question = Question.objects.create(course=self.course, content=f'Q{i}', grade=50)
            self.right.append(Choice.objects.create(question=question, content='yes', is_correct=True))
            self.wrong.append(Choice.objects.create(question=question, content='no'))
        self.client.force_login(self.user)
        self.url = reverse('onlinecourse:submit', args=[self.course.id])

    def take_exam(self, choices):
        Enrollment.objects.get_or_create(user=self.user, course=self.course)
        return self.client.post(self.url, {f'choice_{c.id}': c.id for c in choices}, follow=True)

    def test_all_correct_passes(self):
        response = self.take_exam(self.right)
        self.assertContains(response, 'Congratulations, Test!')
        self.assertEqual(response.context['grade'], 100)

    def test_half_correct_fails(self):
        response = self.take_exam([self.right[0], self.wrong[1]])
        self.assertContains(response, 'Failed')
        self.assertEqual(response.context['grade'], 50)

    def test_selecting_everything_scores_zero(self):
        self.assertEqual(self.take_exam(self.right + self.wrong).context['grade'], 0)

    def test_empty_submission_scores_zero(self):
        self.assertEqual(self.take_exam([]).context['grade'], 0)

    def test_not_enrolled_cannot_submit(self):
        self.client.post(self.url)
        self.assertEqual(Submission.objects.count(), 0)

    def test_other_users_cannot_see_result(self):
        self.take_exam(self.right)
        self.client.force_login(User.objects.create_user('other', password='pw'))
        url = reverse('onlinecourse:exam_result', args=[self.course.id, Submission.objects.get().id])
        self.assertEqual(self.client.get(url).status_code, 404)

    def test_course_page_shows_exam(self):
        response = self.client.get(reverse('onlinecourse:course_details', args=[self.course.id]))
        self.assertContains(response, 'Start Exam')
