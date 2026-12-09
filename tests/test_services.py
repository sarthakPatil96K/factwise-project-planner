import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import storage
from implementation import UserService, TeamService, ProjectBoardService

class ServiceTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.db_dir = Path(self.temp.name) / 'db'
        self.db_file = self.db_dir / 'data.json'
        self.patches = [patch('storage.DB_DIR', self.db_dir), patch('storage.DB_FILE', self.db_file)]
        for p in self.patches: p.start()
        self.users, self.teams, self.boards = UserService(), TeamService(), ProjectBoardService()
    def tearDown(self):
        for p in reversed(self.patches): p.stop()
        self.temp.cleanup()
    def call(self, method, payload): return json.loads(method(json.dumps(payload)))
    def setup_team(self):
        u1 = self.call(self.users.create_user, {'name':'admin','display_name':'Admin'})['id']
        u2 = self.call(self.users.create_user, {'name':'member','display_name':'Member'})['id']
        team = self.call(self.teams.create_team, {'name':'Team A','description':'Example','admin':u1})['id']
        self.teams.add_users_to_team(json.dumps({'id':team,'users':[u2]}))
        return u1,u2,team
    def test_user_name_is_unique_case_insensitively(self):
        self.call(self.users.create_user, {'name':'Alice','display_name':'A'})
        with self.assertRaises(ValueError): self.users.create_user(json.dumps({'name':'alice','display_name':'B'}))
    def test_task_must_be_complete_before_board_closes(self):
        _, member, team = self.setup_team()
        board = self.call(self.boards.create_board, {'name':'Board','description':'','team_id':team})['id']
        task = self.call(self.boards.add_task, {'board_id':board,'title':'Task','description':'','user_id':member})['id']
        with self.assertRaises(ValueError): self.boards.close_board(json.dumps({'id':board}))
        self.boards.update_task_status(json.dumps({'id':task,'status':'COMPLETE'}))
        self.boards.close_board(json.dumps({'id':board}))
        self.assertEqual(self.call(self.boards.list_boards, {'id':team}), [])
    def test_task_assignee_must_be_team_member(self):
        admin, _, team = self.setup_team()
        outsider = self.call(self.users.create_user, {'name':'outsider','display_name':'Outsider'})['id']
        board = self.call(self.boards.create_board, {'name':'Board','description':'','team_id':team})['id']
        with self.assertRaises(ValueError): self.boards.add_task(json.dumps({'board_id':board,'title':'Task','description':'','user_id':outsider}))
    def test_length_limits(self):
        with self.assertRaises(ValueError): self.users.create_user(json.dumps({'name':'x'*65,'display_name':'Name'}))

if __name__ == '__main__': unittest.main()
