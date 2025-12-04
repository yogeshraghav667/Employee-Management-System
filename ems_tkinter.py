
import mysql.connector
import tkinter as tk
from tkinter import ttk, messagebox, simpledialog, filedialog
from datetime import datetime, date
import csv

DB_CONFIG = {
    'host': 'localhost',
    'user': 'root',      # change to your DB user
    'password': 'Munna123@',      # change to your DB password
    'database': 'ems'
}
APP_TITLE = 'Employee Management System - Tkinter (MySQL)'
def connect_db():
    return mysql.connector.connect(**DB_CONFIG)
def init_db():
    db = connect_db()
    cursor = db.cursor()
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS admin (
            id INT AUTO_INCREMENT PRIMARY KEY,
            username VARCHAR(50) UNIQUE,
            password VARCHAR(100)
        ) ENGINE=InnoDB;
    ''')

    cursor.execute('''
        CREATE TABLE IF NOT EXISTS employees (
            id INT AUTO_INCREMENT PRIMARY KEY,
            name VARCHAR(100),
            email VARCHAR(100),
            role VARCHAR(100),
            salary FLOAT,
            joining_date DATE
        ) ENGINE=InnoDB;
    ''')

    cursor.execute('''
        CREATE TABLE IF NOT EXISTS attendance (
            id INT AUTO_INCREMENT PRIMARY KEY,
            emp_id INT,
            date DATE,
            status VARCHAR(20),
            FOREIGN KEY(emp_id) REFERENCES employees(id) ON DELETE CASCADE
        ) ENGINE=InnoDB;
    ''')
    cursor.execute("SELECT COUNT(*) FROM admin")
    if cursor.fetchone()[0] == 0:
        cursor.execute("INSERT INTO admin (username,password) VALUES (%s,%s)", ('admin','password'))
    db.commit()
    cursor.close()
    db.close()
def query(sql, params=(), one=False):
    db = connect_db()
    cur = db.cursor(dictionary=True)
    cur.execute(sql, params)
    rows = cur.fetchall()
    cur.close()
    db.close()
    return rows[0] if one and rows else rows
def execute(sql, params=()):
    db = connect_db()
    cur = db.cursor()
    cur.execute(sql, params)
    db.commit()
    last = cur.lastrowid
    cur.close()
    db.close()
    return last
class EMSApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title(APP_TITLE)
        self.geometry('900x600')
        self.style = ttk.Style(self)
        try:
            self.style.theme_use('clam')
        except Exception:
            pass
        init_db()
        self.create_widgets()
    def create_widgets(self):
        notebook = ttk.Notebook(self)
        notebook.pack(fill='both', expand=True, padx=10, pady=10)
        self.emp_frame = EmployeeFrame(notebook)
        self.att_frame = AttendanceFrame(notebook)
        self.pay_frame = PayrollFrame(notebook)
        notebook.add(self.emp_frame, text='Employees')
        notebook.add(self.att_frame, text='Attendance')
        notebook.add(self.pay_frame, text='Payroll')
        self.emp_frame.set_refresh_callbacks(self.att_frame.reload_employees, self.pay_frame.reload_employees)
        self.att_frame.set_refresh_callback(self.emp_frame.reload_employees)
        self.pay_frame.set_refresh_callback(self.emp_frame.reload_employees)
class EmployeeFrame(ttk.Frame):
    def __init__(self, parent):
        super().__init__(parent)
        self.refresh_att_callback = None
        self.refresh_pay_callback = None
        self.build_ui()
        self.reload_employees()
    def set_refresh_callbacks(self, att_cb, pay_cb):
        self.refresh_att_callback = att_cb
        self.refresh_pay_callback = pay_cb
    def build_ui(self):
        top = ttk.Frame(self)
        top.pack(fill='x', pady=6)
        add_btn = ttk.Button(top, text='Add Employee', command=self.add_employee)
        add_btn.pack(side='left')
        export_btn = ttk.Button(top, text='Export CSV', command=self.export_csv)
        export_btn.pack(side='left', padx=6)
        search_lbl = ttk.Label(top, text='Search:')
        search_lbl.pack(side='left', padx=(20,4))
        self.search_var = tk.StringVar()
        search_entry = ttk.Entry(top, textvariable=self.search_var)
        search_entry.pack(side='left')
        search_entry.bind('<Return>', lambda e: self.reload_employees())
        self.tree = ttk.Treeview(self, columns=('id','name','email','role','salary','joining'), show='headings')
        for col, txt in [('id','ID'),('name','Name'),('email','Email'),('role','Role'),('salary','Salary'),('joining','Joining')]:
            self.tree.heading(col, text=txt)
            self.tree.column(col, width=100 if col=='id' else 140)
        self.tree.pack(fill='both', expand=True, padx=6, pady=6)
        self.tree.bind('<Double-1>', self.on_double_click)
        btn_frame = ttk.Frame(self)
        btn_frame.pack(fill='x', pady=6)
        edit_btn = ttk.Button(btn_frame, text='Edit Selected', command=self.edit_selected)
        edit_btn.pack(side='left')
        del_btn = ttk.Button(btn_frame, text='Delete Selected', command=self.delete_selected)
        del_btn.pack(side='left', padx=6)

    def reload_employees(self):
        for i in self.tree.get_children():
            self.tree.delete(i)
        q = self.search_var.get().strip()
        if q:
            rows = query("SELECT * FROM employees WHERE name LIKE %s OR email LIKE %s", (f"%{q}%", f"%{q}%"))
        else:
            rows = query("SELECT * FROM employees ORDER BY id")
        for r in rows:
            joining = r['joining_date'].isoformat() if r['joining_date'] else ''
            self.tree.insert('', 'end', values=(r['id'], r['name'], r['email'], r.get('role',''), r.get('salary',0), joining))
    def add_employee(self):
        dlg = EmployeeDialog(self, title='Add Employee')
        self.wait_window(dlg)
        if dlg.saved:
            execute("INSERT INTO employees (name,email,role,salary,joining_date) VALUES (%s,%s,%s,%s,%s)",
                    (dlg.name, dlg.email, dlg.role, dlg.salary, dlg.joining_date or None))
            messagebox.showinfo('Saved','Employee added')
            self.reload_employees()
            if self.refresh_att_callback: self.refresh_att_callback()
            if self.refresh_pay_callback: self.refresh_pay_callback()
    def edit_selected(self):
        sel = self.tree.selection()
        if not sel: return messagebox.showwarning('Select','Please select a row')
        item = self.tree.item(sel[0])['values']
        emp_id = item[0]
        row = query('SELECT * FROM employees WHERE id=%s', (emp_id,), one=True)
        dlg = EmployeeDialog(self, title='Edit Employee', data=row)
        self.wait_window(dlg)
        if dlg.saved:
            execute('UPDATE employees SET name=%s,email=%s,role=%s,salary=%s,joining_date=%s WHERE id=%s',
                    (dlg.name, dlg.email, dlg.role, dlg.salary, dlg.joining_date or None, emp_id))
            messagebox.showinfo('Saved','Employee updated')
            self.reload_employees()
            if self.refresh_att_callback: self.refresh_att_callback()
            if self.refresh_pay_callback: self.refresh_pay_callback()
    def on_double_click(self, event):
        self.edit_selected()
    def delete_selected(self):
        sel = self.tree.selection()
        if not sel: return messagebox.showwarning('Select','Please select a row')
        item = self.tree.item(sel[0])['values']
        emp_id = item[0]
        if messagebox.askyesno('Confirm','Delete selected employee?'):
            execute('DELETE FROM employees WHERE id=%s', (emp_id,))
            messagebox.showinfo('Deleted','Employee deleted')
            self.reload_employees()
            if self.refresh_att_callback: self.refresh_att_callback()
            if self.refresh_pay_callback: self.refresh_pay_callback()
    def export_csv(self):
        rows = query('SELECT * FROM employees')
        if not rows:
            return messagebox.showinfo('No data','No employees to export')
        f = filedialog.asksaveasfilename(defaultextension='.csv', filetypes=[('CSV files','*.csv')], title='Save Employees CSV')
        if not f: return
        with open(f, 'w', newline='', encoding='utf-8') as fh:
            writer = csv.writer(fh)
            writer.writerow(['id','name','email','role','salary','joining_date'])
            for r in rows:
                writer.writerow([r['id'], r['name'], r['email'], r.get('role',''), r.get('salary',0), r['joining_date']])
        messagebox.showinfo('Exported', f'Saved to {f}')
class EmployeeDialog(tk.Toplevel):
    def __init__(self, parent, title='Employee', data=None):
        super().__init__(parent)
        self.title(title)
        self.saved = False
        self.data = data or {}
        self.build()
    def build(self):
        frm = ttk.Frame(self)
        frm.pack(padx=12, pady=12, fill='x')
        ttk.Label(frm, text='Name').grid(row=0, column=0, sticky='w')
        self.name_var = tk.StringVar(value=self.data.get('name',''))
        ttk.Entry(frm, textvariable=self.name_var).grid(row=0, column=1, sticky='ew')
        ttk.Label(frm, text='Email').grid(row=1, column=0, sticky='w')
        self.email_var = tk.StringVar(value=self.data.get('email',''))
        ttk.Entry(frm, textvariable=self.email_var).grid(row=1, column=1, sticky='ew')
        ttk.Label(frm, text='Role').grid(row=2, column=0, sticky='w')
        self.role_var = tk.StringVar(value=self.data.get('role',''))
        ttk.Entry(frm, textvariable=self.role_var).grid(row=2, column=1, sticky='ew')
        ttk.Label(frm, text='Salary').grid(row=3, column=0, sticky='w')
        self.salary_var = tk.DoubleVar(value=self.data.get('salary') or 0.0)
        ttk.Entry(frm, textvariable=self.salary_var).grid(row=3, column=1, sticky='ew')
        ttk.Label(frm, text='Joining Date').grid(row=4, column=0, sticky='w')
        self.join_var = tk.StringVar(value=self.data.get('joining_date') and self.data.get('joining_date').isoformat() or '')
        ttk.Entry(frm, textvariable=self.join_var).grid(row=4, column=1, sticky='ew')
        frm.columnconfigure(1, weight=1)
        btns = ttk.Frame(self)
        btns.pack(pady=8)
        ttk.Button(btns, text='Save', command=self.on_save).pack(side='left')
        ttk.Button(btns, text='Cancel', command=self.destroy).pack(side='left', padx=6)
    def on_save(self):
        name = self.name_var.get().strip()
        email = self.email_var.get().strip()
        try:
            salary = float(self.salary_var.get())
        except Exception:
            messagebox.showerror('Invalid','Salary must be a number')
            return
        role = self.role_var.get().strip()
        join = self.join_var.get().strip() or None
        # basic validation
        if not name:
            messagebox.showerror('Invalid','Name required')
            return
        self.name = name
        self.email = email
        self.salary = salary
        self.role = role
        self.joining_date = join
        self.saved = True
        self.destroy()
class AttendanceFrame(ttk.Frame):
    def __init__(self, parent):
        super().__init__(parent)
        self.refresh_emp_cb = None
        self.build_ui()
        self.reload_employees()
        self.reload_records()
    def set_refresh_callback(self, cb):
        self.refresh_emp_cb = cb
    def build_ui(self):
        top = ttk.Frame(self)
        top.pack(fill='x', pady=6)
        ttk.Button(top, text='Export CSV', command=self.export_csv).pack(side='left')

        frm = ttk.Frame(self)
        frm.pack(fill='x', pady=6)
        ttk.Label(frm, text='Employee:').pack(side='left')
        self.emp_combo = ttk.Combobox(frm, state='readonly')
        self.emp_combo.pack(side='left', padx=6)

        ttk.Label(frm, text='Date:').pack(side='left')
        self.date_var = tk.StringVar(value=date.today().isoformat())
        ttk.Entry(frm, textvariable=self.date_var, width=12).pack(side='left', padx=6)

        self.status_var = tk.StringVar(value='Present')
        ttk.Combobox(frm, values=['Present','Absent'], textvariable=self.status_var, width=10).pack(side='left')

        ttk.Button(frm, text='Mark', command=self.mark_attendance).pack(side='left', padx=6)

        # records table
        self.tree = ttk.Treeview(self, columns=('id','emp_id','name','date','status'), show='headings')
        for c,t in [('id','ID'),('emp_id','EmpID'),('name','Name'),('date','Date'),('status','Status')]:
            self.tree.heading(c, text=t)
            self.tree.column(c, width=100 if c=='id' else 140)
        self.tree.pack(fill='both', expand=True, padx=6, pady=6)
    def reload_employees(self):
        rows = query('SELECT id,name FROM employees ORDER BY name')
        self.emps = rows
        names = [f"{r['id']} - {r['name']}" for r in rows]
        self.emp_combo['values'] = names
        if names:
            self.emp_combo.current(0)
    def mark_attendance(self):
        sel = self.emp_combo.get()
        if not sel:
            return messagebox.showwarning('Select','Select employee')
        emp_id = int(sel.split(' - ')[0])
        dt = self.date_var.get().strip()
        try:
            d = datetime.fromisoformat(dt).date()
        except Exception:
            return messagebox.showerror('Invalid','Date must be YYYY-MM-DD')
        status = self.status_var.get()
        # upsert: if record exists for emp + date, update; else insert
        existing = query('SELECT id FROM attendance WHERE emp_id=%s AND date=%s', (emp_id, d), one=True)
        if existing:
            execute('UPDATE attendance SET status=%s WHERE id=%s', (status, existing['id']))
            messagebox.showinfo('Updated','Attendance updated')
        else:
            execute('INSERT INTO attendance (emp_id,date,status) VALUES (%s,%s,%s)', (emp_id, d, status))
            messagebox.showinfo('Saved','Attendance recorded')
        self.reload_records()
    def reload_records(self):
        for i in self.tree.get_children():
            self.tree.delete(i)
        rows = query('SELECT a.id,a.emp_id,e.name,a.date,a.status FROM attendance a LEFT JOIN employees e ON e.id=a.emp_id ORDER BY a.date DESC')
        for r in rows:
            self.tree.insert('', 'end', values=(r['id'], r['emp_id'], r['name'], r['date'].isoformat(), r['status']))
    def export_csv(self):
        rows = query('SELECT a.id,a.emp_id,e.name,a.date,a.status FROM attendance a LEFT JOIN employees e ON e.id=a.emp_id')
        if not rows:
            return messagebox.showinfo('No data','No attendance to export')
        f = filedialog.asksaveasfilename(defaultextension='.csv', filetypes=[('CSV files','*.csv')], title='Save Attendance CSV')
        if not f: return
        with open(f, 'w', newline='', encoding='utf-8') as fh:
            writer = csv.writer(fh)
            writer.writerow(['id','emp_id','name','date','status'])
            for r in rows:
                writer.writerow([r['id'], r['emp_id'], r['name'], r['date'], r['status']])
        messagebox.showinfo('Exported', f'Saved to {f}')
class PayrollFrame(ttk.Frame):
    def __init__(self, parent):
        super().__init__(parent)
        self.refresh_emp_cb = None
        self.build_ui()
    def set_refresh_callback(self, cb):
        self.refresh_emp_cb = cb
    def build_ui(self):
        top = ttk.Frame(self)
        top.pack(fill='x', pady=6)
        ttk.Button(top, text='Export Payroll CSV', command=self.export_payroll_csv).pack(side='left')

        frm = ttk.Frame(self)
        frm.pack(fill='x', pady=6)
        ttk.Label(frm, text='Employee:').pack(side='left')
        self.emp_combo = ttk.Combobox(frm, state='readonly')
        self.emp_combo.pack(side='left', padx=6)

        ttk.Label(frm, text='Month (YYYY-MM):').pack(side='left')
        self.month_var = tk.StringVar(value=datetime.now().strftime('%Y-%m'))
        ttk.Entry(frm, textvariable=self.month_var, width=12).pack(side='left', padx=6)

        ttk.Button(frm, text='Generate', command=self.generate_payroll).pack(side='left', padx=6)

        # results
        self.text = tk.Text(self, height=12)
        self.text.pack(fill='both', expand=True, padx=6, pady=6)
        self.reload_employees()
    def reload_employees(self):
        rows = query('SELECT id,name FROM employees ORDER BY name')
        names = [f"{r['id']} - {r['name']}" for r in rows]
        self.emp_combo['values'] = names
        if names:
            self.emp_combo.current(0)
    def generate_payroll(self):
        sel = self.emp_combo.get()
        if not sel:
            return messagebox.showwarning('Select','Select employee')
        emp_id = int(sel.split(' - ')[0])
        month = self.month_var.get().strip()
        try:
            ym = datetime.fromisoformat(month + '-01')
        except Exception:
            return messagebox.showerror('Invalid','Month must be YYYY-MM')
        year = ym.year
        mon = ym.month
        # fetch salary
        emp = query('SELECT * FROM employees WHERE id=%s', (emp_id,), one=True)
        if not emp:
            return messagebox.showerror('Not found','Employee not found')
        salary = emp.get('salary') or 0.0
        like_pattern = month + '%'
        rows = query("SELECT COUNT(*) AS c FROM attendance WHERE emp_id=%s AND status=%s AND DATE_FORMAT(date, '%Y-%m')=%s", (emp_id, 'Present', month), one=True)
        present_days = rows['c'] if rows else 0
        daily = salary / 30 if salary else 0
        total = round(present_days * daily,2)
        self.text.delete('1.0', tk.END)
        out = f"""Payroll for {emp['name']}
Month: {month}
Present Days: {present_days}
Salary: {total}"""
        self.text.insert(tk.END, out)
    def export_payroll_csv(self):
        f = filedialog.asksaveasfilename(defaultextension='.csv', filetypes=[('CSV files','*.csv')], title='Save Payroll CSV')
        if not f: return
        month = datetime.now().strftime('%Y-%m')
        rows = query('SELECT id,name,salary FROM employees')
        with open(f, 'w', newline='', encoding='utf-8') as fh:
            w = csv.writer(fh)
            w.writerow(['emp_id','name','month','present_days','calculated_salary'])
            for emp in rows:
                emp_id = emp['id']
                salary = emp.get('salary') or 0
                cnt = query("SELECT COUNT(*) AS c FROM attendance WHERE emp_id=%s AND status=%s AND DATE_FORMAT(date, '%Y-%m')=%s", (emp_id, 'Present', month), one=True)
                present = cnt['c'] if cnt else 0
                total = round((salary/30 if salary else 0) * present,2)
                w.writerow([emp_id, emp['name'], month, present, total])
        messagebox.showinfo('Exported', f'Saved payrolls to {f}')
# ---------------- MAIN -----------------
if __name__ == '__main__':
    try:
        init_db()
    except mysql.connector.Error as e:
        tk.Tk().withdraw()
        messagebox.showerror('DB Error', f'Could not connect to MySQL with provided settings:\n{e}')
        raise SystemExit(1)
    app = EMSApp()
    app.mainloop()