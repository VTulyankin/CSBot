import sqlite3
from datetime import datetime
import logging
from ticket_status import TicketStatus

logger = logging.getLogger(__name__)


class TicketDatabase:
    def __init__(self, db_name='tickets.db'):
        self.db_name = db_name
        self.init_database()

    def init_database(self):
        conn = sqlite3.connect(self.db_name)
        cursor = conn.cursor()

        cursor.execute('''
        CREATE TABLE IF NOT EXISTS tickets (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            username TEXT,
            first_name TEXT,
            last_name TEXT,
            category TEXT NOT NULL,
            issue_type TEXT NOT NULL,
            problem TEXT NOT NULL,
            description TEXT,
            photo TEXT,
            additional_data_name TEXT,
            additional_data_value TEXT,
            full_name TEXT,
            department TEXT,
            contact TEXT,
            status TEXT DEFAULT 'draft',
            created_at TEXT,
            updated_at TEXT,
            assigned_admins TEXT,
            group_message_id INTEGER
        )
        ''')

        cursor.execute('''
        CREATE TABLE IF NOT EXISTS user_profiles (
            user_id INTEGER PRIMARY KEY,
            full_name TEXT NOT NULL,
            department TEXT NOT NULL,
            contact TEXT NOT NULL,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
        ''')

        conn.commit()
        conn.close()

    def create_ticket(self, user_id, username, first_name, last_name, category, issue_type, problem,
                      description, photo, additional_data_name, additional_data_value,
                      full_name, department, contact):
        conn = sqlite3.connect(self.db_name)
        cursor = conn.cursor()

        local_time = datetime.now().strftime('%Y-%m-%d %H:%M:%S')

        cursor.execute('''
        INSERT INTO tickets (user_id, username, first_name, last_name, category, issue_type, problem,
                           description, photo, additional_data_name, additional_data_value,
                           full_name, department, contact, status, created_at, updated_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', (user_id, username, first_name, last_name, category, issue_type, problem,
              description, photo, additional_data_name, additional_data_value,
              full_name, department, contact, TicketStatus.NEW, local_time, local_time))

        ticket_id = cursor.lastrowid
        conn.commit()
        conn.close()
        return ticket_id

    def update_ticket_description(self, ticket_id, description):
        conn = sqlite3.connect(self.db_name)
        cursor = conn.cursor()

        local_time = datetime.now().strftime('%Y-%m-%d %H:%M:%S')

        cursor.execute('''
        UPDATE tickets SET description = ?, updated_at = ?
        WHERE id = ?
        ''', (description, local_time, ticket_id))

        conn.commit()
        conn.close()

    def update_ticket_photo(self, ticket_id, photo):
        conn = sqlite3.connect(self.db_name)
        cursor = conn.cursor()

        local_time = datetime.now().strftime('%Y-%m-%d %H:%M:%S')

        cursor.execute('''
        UPDATE tickets SET photo = ?, updated_at = ?
        WHERE id = ?
        ''', (photo, local_time, ticket_id))

        conn.commit()
        conn.close()

    def update_ticket_additional_data(self, ticket_id, data_name, data_value):
        conn = sqlite3.connect(self.db_name)
        cursor = conn.cursor()

        local_time = datetime.now().strftime('%Y-%m-%d %H:%M:%S')

        cursor.execute('''
        UPDATE tickets SET additional_data_name = ?, additional_data_value = ?, updated_at = ?
        WHERE id = ?
        ''', (data_name, data_value, local_time, ticket_id))

        conn.commit()
        conn.close()

    def get_ticket(self, ticket_id):
        conn = sqlite3.connect(self.db_name)
        cursor = conn.cursor()

        cursor.execute('SELECT * FROM tickets WHERE id = ?', (ticket_id,))
        row = cursor.fetchone()
        conn.close()

        if row:
            return self._row_to_dict(cursor, row)
        return None

    def get_user_tickets(self, user_id):
        conn = sqlite3.connect(self.db_name)
        cursor = conn.cursor()

        cursor.execute('''
        SELECT * FROM tickets
        WHERE user_id = ? AND status != 'draft'
        ORDER BY created_at DESC
        ''', (user_id,))

        rows = cursor.fetchall()
        conn.close()
        return [self._row_to_dict(cursor, row) for row in rows]

    def get_all_tickets(self, status=None):
        conn = sqlite3.connect(self.db_name)
        cursor = conn.cursor()

        if status:
            cursor.execute('''
            SELECT * FROM tickets
            WHERE status = ?
            ORDER BY created_at DESC
            ''', (status,))
        else:
            cursor.execute('''
            SELECT * FROM tickets
            WHERE status != 'draft'
            ORDER BY created_at DESC
            ''')

        rows = cursor.fetchall()
        conn.close()
        return [self._row_to_dict(cursor, row) for row in rows]

    def get_admin_tickets(self, admin_id):
        conn = sqlite3.connect(self.db_name)
        cursor = conn.cursor()

        cursor.execute('''
        SELECT * FROM tickets
        WHERE assigned_admins LIKE ? AND status != 'draft'
        ORDER BY created_at DESC
        ''', (f'%{admin_id}%',))

        rows = cursor.fetchall()
        conn.close()

        tickets = [self._row_to_dict(cursor, row) for row in rows]
        return [t for t in tickets if admin_id in t.get('assigned_admins', [])]

    def update_ticket_status(self, ticket_id, status):
        conn = sqlite3.connect(self.db_name)
        cursor = conn.cursor()

        local_time = datetime.now().strftime('%Y-%m-%d %H:%M:%S')

        cursor.execute('''
        UPDATE tickets SET status = ?, updated_at = ?
        WHERE id = ?
        ''', (status, local_time, ticket_id))

        conn.commit()
        conn.close()

    def assign_admin(self, ticket_id, admin_id):
        ticket = self.get_ticket(ticket_id)

        if ticket:
            assigned_admins = ticket.get('assigned_admins', [])

            if admin_id not in assigned_admins:
                assigned_admins.append(admin_id)

                conn = sqlite3.connect(self.db_name)
                cursor = conn.cursor()

                local_time = datetime.now().strftime('%Y-%m-%d %H:%M:%S')

                cursor.execute('''
                UPDATE tickets
                SET assigned_admins = ?, status = ?, updated_at = ?
                WHERE id = ?
                ''', (','.join(map(str, assigned_admins)), TicketStatus.IN_PROGRESS, local_time, ticket_id))

                conn.commit()
                conn.close()

    def unassign_admin(self, ticket_id, admin_id):
        ticket = self.get_ticket(ticket_id)

        if ticket:
            assigned_admins = ticket.get('assigned_admins', [])

            if admin_id in assigned_admins:
                assigned_admins.remove(admin_id)
                new_status = TicketStatus.NEW if not assigned_admins else ticket['status']

                conn = sqlite3.connect(self.db_name)
                cursor = conn.cursor()

                local_time = datetime.now().strftime('%Y-%m-%d %H:%M:%S')

                cursor.execute('''
                UPDATE tickets
                SET assigned_admins = ?, status = ?, updated_at = ?
                WHERE id = ?
                ''', (','.join(map(str, assigned_admins)), new_status, local_time, ticket_id))

                conn.commit()
                conn.close()

    def update_group_message_id(self, ticket_id, message_id):
        conn = sqlite3.connect(self.db_name)
        cursor = conn.cursor()

        cursor.execute('''
        UPDATE tickets SET group_message_id = ?
        WHERE id = ?
        ''', (message_id, ticket_id))

        conn.commit()
        conn.close()

    def delete_user_draft_tickets(self, user_id):
        conn = sqlite3.connect(self.db_name)
        cursor = conn.cursor()

        cursor.execute('''
        DELETE FROM tickets WHERE user_id = ? AND status = 'draft'
        ''', (user_id,))

        conn.commit()
        conn.close()

    def save_user_profile(self, user_id, full_name, department, contact):
        conn = sqlite3.connect(self.db_name)
        cursor = conn.cursor()

        cursor.execute('''
        INSERT OR REPLACE INTO user_profiles (user_id, full_name, department, contact, updated_at)
        VALUES (?, ?, ?, ?, CURRENT_TIMESTAMP)
        ''', (user_id, full_name, department, contact))

        conn.commit()
        conn.close()

    def get_user_profile(self, user_id):
        conn = sqlite3.connect(self.db_name)
        cursor = conn.cursor()

        cursor.execute('SELECT * FROM user_profiles WHERE user_id = ?', (user_id,))
        row = cursor.fetchone()
        conn.close()

        if row:
            return {
                'user_id': row[0],
                'full_name': row[1],
                'department': row[2],
                'contact': row[3],
                'updated_at': row[4]
            }
        return None

    def _row_to_dict(self, cursor, row):
        columns = [description[0] for description in cursor.description]
        ticket_dict = dict(zip(columns, row))

        if ticket_dict.get('assigned_admins'):
            ticket_dict['assigned_admins'] = [int(x) for x in ticket_dict['assigned_admins'].split(',') if x]
        else:
            ticket_dict['assigned_admins'] = []

        return ticket_dict
