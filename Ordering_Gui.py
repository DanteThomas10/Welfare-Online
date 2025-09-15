import csv
import tkinter as tk
from tkinter import messagebox, simpledialog
from tkinter import font


class MealOrderApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Meal Ordering System")
        self.root.geometry("600x600")
        self.root.configure(bg='#fafafa')
        self.root.resizable(True, True)
                          
        self.breakfast_menu = self.load_menu('breakfast.csv')
        self.lunch_menu = self.load_menu('lunch.csv')

        self.valid_users = {
            "admin": "admin",
            "user1": "pass1",
            "user2": "pass2"
        }

        self.create_main_menu()

    def load_menu(self, filename):
        menu = {}
        try:
            with open(filename, mode='r', newline='') as csvfile:
                reader = csv.DictReader(csvfile)
                for row in reader:
                    day = row['Day']
                    menu[day] = {key: row[key] for key in row.keys() if key != 'Day'}
        except FileNotFoundError:
            messagebox.showwarning("File Not Found", f"{filename} is missing.")
            return {}
        except Exception as e:
            messagebox.showerror("Error", f"Error loading menu: {e}")
            return {}
        return menu

    def create_main_menu(self):
        title_font = font.Font(family="Helvetica", size=18, weight="bold")
        title_label = tk.Label(self.root, text="Welcome to the Meal Ordering System", font=title_font, bg='#fafafa',
                               fg="#3a3a3a")
        title_label.pack(pady=30)

        button_font = font.Font(family="Arial", size=12)
        self.create_button("Admin Login", self.show_login_window, button_font).pack(pady=10)
        self.create_button("Make Order", self.make_order, button_font).pack(pady=10)
        self.create_button("View Favorite Orders", self.view_faves, button_font).pack(pady=10)
        self.create_button("Exit", self.root.quit, button_font).pack(pady=10)

    def create_button(self, text, command, button_font):
        button = tk.Button(self.root, text=text, font=button_font, bg="#4CAF50", fg="white", width=20, height=2,
                           relief="flat")
        button.bind("<Enter>", lambda e: button.config(bg="#45a049"))
        button.bind("<Leave>", lambda e: button.config(bg="#4CAF50"))
        button.config(command=command)
        return button

    def show_login_window(self):
        self.login_window = tk.Toplevel(self.root)
        self.login_window.title("Login")
        self.login_window.geometry("400x300")

        tk.Label(self.login_window, text="Username:", font=("Arial", 12)).pack(pady=10)
        self.username_entry = tk.Entry(self.login_window, font=("Arial", 12))
        self.username_entry.pack(pady=10)

        tk.Label(self.login_window, text="Password:", font=("Arial", 12)).pack(pady=10)
        self.password_entry = tk.Entry(self.login_window, font=("Arial", 12), show="*")
        self.password_entry.pack(pady=10)

        tk.Button(self.login_window, text="Login", font=("Arial", 12), command=self.login, bg="#4CAF50",
                  fg="white").pack(pady=20)

    def login(self):
        username = self.username_entry.get()
        password = self.password_entry.get()

        if self.valid_users.get(username) == password:
            messagebox.showinfo("Login Successful", f"Welcome, {username}!")
            self.login_window.destroy()
            self.create_admin_window()
        else:
            messagebox.showerror("Login Failed", "Invalid username or password")

    def create_admin_window(self):
        self.admin_window = tk.Toplevel(self.root)
        self.admin_window.title("Admin Panel")
        self.admin_window.geometry("400x300")

        title_font = font.Font(family="Helvetica", size=16, weight="bold")
        title_label = tk.Label(self.admin_window, text="Welcome Admin", font=title_font, fg="#3a3a3a")
        title_label.pack(pady=20)

        self.update_menu_button = tk.Button(self.admin_window, text="Update Menu", font=("Arial", 12),
                                            command=self.update_menu, bg="#4CAF50", fg="white")
        self.update_menu_button.pack(pady=30)

    def update_menu(self):
        self.update_window = tk.Toplevel(self.admin_window)
        self.update_window.title("Update Menu")
        self.update_window.geometry("600x400")

        tk.Label(self.update_window, text="Select a Day to Update:", font=("Arial", 12)).pack(pady=10)

        self.day_var = tk.StringVar()
        days = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday']
        self.day_var.set(days[0])  # Default selection

        day_menu = tk.OptionMenu(self.update_window, self.day_var, *days)
        day_menu.pack(pady=10)

        tk.Button(self.update_window, text="Load Menu", command=self.display_menu_items, bg="#4CAF50",
                  fg="white").pack(pady=10)

        self.menu_frame = tk.Frame(self.update_window)
        self.menu_frame.pack(pady=20)

    def display_menu_items(self):
        for widget in self.menu_frame.winfo_children():
            widget.destroy()

        day = self.day_var.get()
        menu = self.breakfast_menu

        if day not in menu:
            tk.Label(self.menu_frame, text=f"No menu available for {day}.", font=("Arial", 10)).pack()
            return

        tk.Label(self.menu_frame, text=f"Menu for {day}:", font=("Arial", 12, "bold")).pack(pady=10)

        self.selected_items = []
        items = menu[day]

        for key, value in items.items():
            if value:  # Skip empty items
                var = tk.BooleanVar(value=False)
                checkbox = tk.Checkbutton(self.menu_frame, text=f"{key}: {value}", variable=var, bg="#fafafa")
                checkbox.pack(anchor=tk.W)
                self.selected_items.append((key, var))

        tk.Button(self.menu_frame, text="Remove Selected", command=lambda: self.remove_items(menu, day),
                  bg="#FF5733", fg="white").pack(pady=10)

    def remove_items(self, menu, day):
        # Check if the day exists in the menu
        if day not in menu:
            messagebox.showerror("Error", f"No menu available for {day}.")
            return

        # Collect keys to remove
        to_remove = [key for key, var in self.selected_items if var.get()]

        if not to_remove:
            messagebox.showinfo("No Selection", "No items selected for removal.")
            return

        # Remove selected items from the day's menu
        for key in to_remove:
            if key in menu[day]:
                del menu[day][key]

        # Save the updated menu back to the file
        self.save_menu_to_csv(menu, 'breakfast.csv')

        # Display success message
        messagebox.showinfo("Menu Updated", f"Successfully removed items: {', '.join(to_remove)}")
        self.display_menu_items()  # Refresh the menu display


    def save_menu_to_csv(self, menu, filename):
        try:
            # Dynamically gather all possible keys (fieldnames) from the menu
            all_keys = {'Day'}  # Start with 'Day'
            for day_menu in menu.values():
                all_keys.update(day_menu.keys())
            
            fieldnames = list(all_keys)

            # Write the updated menu to the CSV file
            with open(filename, mode='w', newline='') as csvfile:
                writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
                writer.writeheader()

                for day, items in menu.items():
                    row = {'Day': day}
                    row.update(items)
                    writer.writerow(row)

            messagebox.showinfo("Success", "Menu saved successfully.")
        except Exception as e:
            messagebox.showerror("Error", f"Failed to save menu: {e}")



    def make_order(self):
        self.order_window = tk.Toplevel(self.root)
        self.order_window.title("Make an Order")
        self.order_window.geometry("600x600")

        tk.Label(self.order_window, text="Choose a Meal Type:", font=("Arial", 12)).pack(pady=10)

        self.meal_type_var = tk.StringVar()
        self.meal_type_var.set("breakfast")  # Default to breakfast

        tk.Radiobutton(self.order_window, text="Breakfast", variable=self.meal_type_var, value="breakfast").pack()
        tk.Radiobutton(self.order_window, text="Lunch", variable=self.meal_type_var, value="lunch").pack()

        tk.Label(self.order_window, text="Select a Day:", font=("Arial", 12)).pack(pady=10)

        self.order_day_var = tk.StringVar()
        days = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday']
        self.order_day_var.set(days[0])  # Default selection

        day_menu = tk.OptionMenu(self.order_window, self.order_day_var, *days)
        day_menu.pack(pady=10)

        tk.Label(self.order_window, text="Delivery or Pickup:", font=("Arial", 12)).pack(pady=10)

        self.delivery_pickup_var = tk.StringVar()
        self.delivery_pickup_var.set("pickup")  # Default to pickup

        tk.Radiobutton(self.order_window, text="Pickup", variable=self.delivery_pickup_var, value="pickup").pack()
        tk.Radiobutton(self.order_window, text="Delivery", variable=self.delivery_pickup_var, value="delivery").pack()

        tk.Button(self.order_window, text="Load Menu", command=self.display_order_menu, bg="#4CAF50", fg="white").pack(pady=10)

        self.order_frame = tk.Frame(self.order_window)
        self.order_frame.pack(pady=20)


    def display_order_menu(self):
        for widget in self.order_frame.winfo_children():
            widget.destroy()

        meal_type = self.meal_type_var.get()
        day = self.order_day_var.get()
        menu = self.breakfast_menu if meal_type == 'breakfast' else self.lunch_menu

        if day not in menu or not menu[day]:
            tk.Label(self.order_frame, text=f"No menu available for {day}.", font=("Arial", 10)).pack()
            return

        tk.Label(self.order_frame, text=f"Menu for {day}:", font=("Arial", 12, "bold")).pack(pady=10)

        self.selected_order = []
        items = menu[day]

        for key, value in items.items():
            if value:  # Skip empty items
                var = tk.BooleanVar(value=False)
                checkbox = tk.Checkbutton(self.order_frame, text=f"{key}: {value}", variable=var, bg="#fafafa")
                checkbox.pack(anchor=tk.W)
                self.selected_order.append((key, var))

        tk.Button(self.order_frame, text="Submit Order", command=self.submit_order, bg="#4CAF50", fg="white").pack(
            pady=10)

    def submit_order(self):
        ordered_items = [key for key, var in self.selected_order if var.get()]
        delivery_pickup = self.delivery_pickup_var.get()

        if not ordered_items:
            messagebox.showwarning("No Items Selected", "Please select at least one item to place an order.")
            return

        order_summary = "\n".join(ordered_items)
        delivery_info = f"Your order will be ready for {delivery_pickup}."
        messagebox.showinfo("Order Placed", f"Your order has been placed:\n\n{order_summary}\n\n{delivery_info}")
        self.order_window.destroy()


    def view_faves(self):
        messagebox.showinfo("Favorites", "Viewing your favorite orders...")


if __name__ == "__main__":
    root = tk.Tk()
    app = MealOrderApp(root)
    root.mainloop()
