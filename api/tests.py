from django.test import TestCase
from django.contrib.auth.models import User
from rest_framework.test import APITestCase, APIClient
from rest_framework import status
from .models import ToDos


class TodoAPIPermissionTests(APITestCase):
    def setUp(self):
        self.user1 = User.objects.create_user(username='user1', password='testpass123')
        self.user2 = User.objects.create_user(username='user2', password='testpass123')
        
        self.todo1 = ToDos.objects.create(
            title='User1 Todo',
            desc='This is user1 todo',
            completed=False,
            priority=1,
            user=self.user1
        )
        self.todo2 = ToDos.objects.create(
            title='User2 Todo',
            desc='This is user2 todo',
            completed=False,
            priority=1,
            user=self.user2
        )
        
        self.client = APIClient()

    def test_user_cannot_see_others_todos(self):
        self.client.login(username='user1', password='testpass123')
        response = self.client.get('/api/todo/')
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data), 1)
        self.assertEqual(response.data[0]['title'], 'User1 Todo')

    def test_user_cannot_access_others_todo_detail(self):
        self.client.login(username='user1', password='testpass123')
        response = self.client.get(f'/api/todo/{self.todo2.id}/')
        
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_user_cannot_delete_others_todo(self):
        self.client.login(username='user1', password='testpass123')
        response = self.client.delete(f'/api/todo/{self.todo2.id}/')
        
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)
        self.assertTrue(ToDos.objects.filter(id=self.todo2.id).exists())

    def test_user_cannot_update_others_todo(self):
        self.client.login(username='user1', password='testpass123')
        response = self.client.put(
            f'/api/todo/{self.todo2.id}/',
            {'title': 'Hacked Title', 'completed': True},
            format='json'
        )
        
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)
        self.todo2.refresh_from_db()
        self.assertEqual(self.todo2.title, 'User2 Todo')

    def test_unauthenticated_user_cannot_access_todos(self):
        response = self.client.get('/api/todo/')
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)


class TodoAPIFilterTests(APITestCase):
    def setUp(self):
        self.user = User.objects.create_user(username='testuser', password='testpass123')
        
        self.active_todo1 = ToDos.objects.create(
            title='Active Todo 1',
            desc='This is active',
            completed=False,
            priority=1,
            user=self.user
        )
        self.active_todo2 = ToDos.objects.create(
            title='Active Todo 2',
            desc='This is also active',
            completed=False,
            priority=2,
            user=self.user
        )
        self.completed_todo = ToDos.objects.create(
            title='Completed Todo',
            desc='This is done',
            completed=True,
            priority=3,
            user=self.user
        )
        
        self.client = APIClient()
        self.client.login(username='testuser', password='testpass123')

    def test_filter_all_todos(self):
        response = self.client.get('/api/todo/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data), 3)

    def test_filter_active_todos_with_false(self):
        response = self.client.get('/api/todo/?completed=false')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data), 2)
        titles = [todo['title'] for todo in response.data]
        self.assertIn('Active Todo 1', titles)
        self.assertIn('Active Todo 2', titles)
        self.assertNotIn('Completed Todo', titles)

    def test_filter_active_todos_with_0(self):
        response = self.client.get('/api/todo/?completed=0')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data), 2)

    def test_filter_completed_todos_with_true(self):
        response = self.client.get('/api/todo/?completed=true')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data), 1)
        self.assertEqual(response.data[0]['title'], 'Completed Todo')

    def test_filter_completed_todos_with_1(self):
        response = self.client.get('/api/todo/?completed=1')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data), 1)

    def test_filter_case_insensitive(self):
        response1 = self.client.get('/api/todo/?completed=TRUE')
        response2 = self.client.get('/api/todo/?completed=True')
        response3 = self.client.get('/api/todo/?completed=true')
        
        self.assertEqual(len(response1.data), 1)
        self.assertEqual(len(response2.data), 1)
        self.assertEqual(len(response3.data), 1)

    def test_filter_with_search(self):
        response = self.client.get('/api/todo/?search=Active&completed=false')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data), 2)
        
        response = self.client.get('/api/todo/?search=Active&completed=true')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data), 0)


class TodoAPICRUDTests(APITestCase):
    def setUp(self):
        self.user = User.objects.create_user(username='testuser', password='testpass123')
        self.client = APIClient()
        self.client.login(username='testuser', password='testpass123')

    def test_create_todo(self):
        data = {
            'title': 'New Todo',
            'desc': 'Test description',
            'completed': False,
            'priority': 2
        }
        response = self.client.post('/api/todo/', data, format='multipart')
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        
        todo = ToDos.objects.get(id=response.data['id'])
        self.assertEqual(todo.title, 'New Todo')
        self.assertEqual(todo.user, self.user)

    def test_read_todo(self):
        todo = ToDos.objects.create(
            title='Test Todo',
            desc='Test desc',
            completed=False,
            priority=1,
            user=self.user
        )
        response = self.client.get(f'/api/todo/{todo.id}/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['title'], 'Test Todo')

    def test_update_todo(self):
        todo = ToDos.objects.create(
            title='Original Title',
            desc='Original desc',
            completed=False,
            priority=1,
            user=self.user
        )
        data = {
            'title': 'Updated Title',
            'completed': True
        }
        response = self.client.put(f'/api/todo/{todo.id}/', data, format='json')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        
        todo.refresh_from_db()
        self.assertEqual(todo.title, 'Updated Title')
        self.assertTrue(todo.completed)

    def test_delete_todo(self):
        todo = ToDos.objects.create(
            title='To be deleted',
            desc='Test',
            completed=False,
            priority=1,
            user=self.user
        )
        response = self.client.delete(f'/api/todo/{todo.id}/')
        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)
        self.assertFalse(ToDos.objects.filter(id=todo.id).exists())


class TodoAPIBatchOperationTests(APITestCase):
    def setUp(self):
        self.user1 = User.objects.create_user(username='user1', password='testpass123')
        self.user2 = User.objects.create_user(username='user2', password='testpass123')
        
        self.todo1 = ToDos.objects.create(
            title='User1 Todo 1',
            desc='This is user1 todo 1',
            completed=False,
            priority=1,
            user=self.user1
        )
        self.todo2 = ToDos.objects.create(
            title='User1 Todo 2',
            desc='This is user1 todo 2',
            completed=False,
            priority=2,
            user=self.user1
        )
        self.todo3 = ToDos.objects.create(
            title='User1 Todo 3',
            desc='This is user1 todo 3',
            completed=True,
            priority=3,
            user=self.user1
        )
        
        self.todo4 = ToDos.objects.create(
            title='User2 Todo 1',
            desc='This is user2 todo 1',
            completed=False,
            priority=1,
            user=self.user2
        )
        self.todo5 = ToDos.objects.create(
            title='User2 Todo 2',
            desc='This is user2 todo 2',
            completed=False,
            priority=2,
            user=self.user2
        )
        
        self.client = APIClient()

    def test_batch_complete_own_todos(self):
        self.client.login(username='user1', password='testpass123')
        
        data = {
            'ids': [self.todo1.id, self.todo2.id]
        }
        response = self.client.post('/api/todo/batch-complete/', data, format='json')
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['updated_count'], 2)
        
        self.todo1.refresh_from_db()
        self.todo2.refresh_from_db()
        self.assertTrue(self.todo1.completed)
        self.assertTrue(self.todo2.completed)
        self.assertIsNotNone(self.todo1.datecompleted)
        self.assertIsNotNone(self.todo2.datecompleted)

    def test_batch_complete_with_empty_ids(self):
        self.client.login(username='user1', password='testpass123')
        
        data = {
            'ids': []
        }
        response = self.client.post('/api/todo/batch-complete/', data, format='json')
        
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('error', response.data)

    def test_batch_complete_without_ids(self):
        self.client.login(username='user1', password='testpass123')
        
        data = {}
        response = self.client.post('/api/todo/batch-complete/', data, format='json')
        
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_batch_delete_own_todos(self):
        self.client.login(username='user1', password='testpass123')
        
        todo_ids = [self.todo1.id, self.todo2.id]
        data = {
            'ids': todo_ids
        }
        response = self.client.post('/api/todo/batch-delete/', data, format='json')
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['deleted_count'], 2)
        
        for todo_id in todo_ids:
            self.assertFalse(ToDos.objects.filter(id=todo_id).exists())
        
        self.assertTrue(ToDos.objects.filter(id=self.todo3.id).exists())

    def test_batch_delete_with_empty_ids(self):
        self.client.login(username='user1', password='testpass123')
        
        data = {
            'ids': []
        }
        response = self.client.post('/api/todo/batch-delete/', data, format='json')
        
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_batch_complete_cannot_complete_others_todos(self):
        self.client.login(username='user1', password='testpass123')
        
        data = {
            'ids': [self.todo1.id, self.todo4.id, self.todo5.id]
        }
        response = self.client.post('/api/todo/batch-complete/', data, format='json')
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['updated_count'], 1)
        
        self.todo1.refresh_from_db()
        self.assertTrue(self.todo1.completed)
        
        self.todo4.refresh_from_db()
        self.todo5.refresh_from_db()
        self.assertFalse(self.todo4.completed)
        self.assertFalse(self.todo5.completed)
        self.assertIsNone(self.todo4.datecompleted)
        self.assertIsNone(self.todo5.datecompleted)

    def test_batch_delete_cannot_delete_others_todos(self):
        self.client.login(username='user1', password='testpass123')
        
        data = {
            'ids': [self.todo1.id, self.todo4.id, self.todo5.id]
        }
        response = self.client.post('/api/todo/batch-delete/', data, format='json')
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['deleted_count'], 1)
        
        self.assertFalse(ToDos.objects.filter(id=self.todo1.id).exists())
        
        self.assertTrue(ToDos.objects.filter(id=self.todo4.id).exists())
        self.assertTrue(ToDos.objects.filter(id=self.todo5.id).exists())

    def test_unauthenticated_user_cannot_batch_complete(self):
        data = {
            'ids': [self.todo1.id, self.todo2.id]
        }
        response = self.client.post('/api/todo/batch-complete/', data, format='json')
        
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_unauthenticated_user_cannot_batch_delete(self):
        data = {
            'ids': [self.todo1.id, self.todo2.id]
        }
        response = self.client.post('/api/todo/batch-delete/', data, format='json')
        
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_batch_complete_partial_own_todos(self):
        self.client.login(username='user1', password='testpass123')
        
        non_existent_id = 999999
        data = {
            'ids': [self.todo1.id, non_existent_id, self.todo2.id]
        }
        response = self.client.post('/api/todo/batch-complete/', data, format='json')
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['updated_count'], 2)
        
        self.todo1.refresh_from_db()
        self.todo2.refresh_from_db()
        self.assertTrue(self.todo1.completed)
        self.assertTrue(self.todo2.completed)
