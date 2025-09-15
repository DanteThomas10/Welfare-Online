import csv
import datetime
import os
import json
from refund_manager import RefundManager
import smtplib
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText


def load_menu(filename):
    """Load the menu from a CSV file and return it as a dictionary."""
    menu = {}
    try:
        with open(filename, mode='r', newline='') as csvfile:
            reader = csv.DictReader(csvfile)
            for row in reader:
                day = row['Day']
                menu[day] = {key: row[key] for key in row.keys() if key != 'Day'}
    except FileNotFoundError:
        print(f"Error: {filename} not found.")
        return {}
    except Exception as e:
        print(f"Error loading menu from {filename}: {e}")
        return {}
    
    return menu

def mainMenu():
    """Main menu to let user interact with the system."""
    refund_manager = RefundManager()

    while True:
        print("\n1. Make Order")
        print("2. View Favorite Orders")
        print("3. Request Refund")
        print("4. Cancel Delivery")
        print("5. Exit")
        choice = input("Choose an option (1/2/3/4): ").strip()

        if choice == '1':
            makeOrder()
        elif choice == '2':
            viewFaves()
        elif choice == '3':
            refund_manager.request_refund()  # Use RefundManager for refunds
        elif choice == '4':
            cancel_delivery()
        elif choice == '5':
            print("Goodbye!")
            break
        else:
            print("Invalid choice, please try again.")

def get_meal_choices(menu, day, is_lunch_time=False):
    """Display and get meal choices for a specific day."""
    if day not in menu:
        print(f"Error: No menu available for {day}.")
        return None, None, None, None, None
    
    choices = menu[day]
    print(f"Available meals for {day}:")
    
    main_choices = [choices[f'Main {i}'] for i in range(1, 6) if choices.get(f'Main {i}') ]
    side_choices = [choices[f'Side {i}'] for i in range(1, 6) if choices.get(f'Side {i}') ]
    
    # Print main and side options
    print("Main options:")
    for idx, item in enumerate(main_choices, 1):
        print(f"{idx}. {item}")
    
    print("\nSide options:")
    for idx, item in enumerate(side_choices, 1):
        print(f"{idx}. {item}")
    
    # Print additional side options if it's lunch time
    additional_sides = []
    if is_lunch_time:
        additional_sides = [choices[f'Additional side {i}'] for i in range(1, 4) if choices.get(f'Additional side {i}') ]
        print("\nAdditional side options:")
        for idx, item in enumerate(additional_sides, 1):
            print(f"{idx}. {item}")
    
    # Get user selections with error handling
    main_choice = None
    while main_choice is None:
        try:
            main_choice = int(input("Choose the number of the Main course: ")) - 1
            if main_choice < 0 or main_choice >= len(main_choices):
                raise ValueError("Invalid choice, please select a valid main course number.")
        except ValueError as e:
            print(e)
            main_choice = None
    
    side_choice = None
    while side_choice is None:
        try:
            side_choice = int(input("Choose the number of the Side dish: ")) - 1
            if side_choice < 0 or side_choice >= len(side_choices):
                raise ValueError("Invalid choice, please select a valid side dish number.")
        except ValueError as e:
            print(e)
            side_choice = None
    
    # If it's lunch time, ask if they want an additional side
    additional_side_choice = None
    if is_lunch_time:
        additional_side_choice = input("Would you like to choose an additional side? (y/n): ").strip().lower()
        if additional_side_choice == 'y':
            while True:
                try:
                    additional_side_idx = int(input(f"Choose the number of the Additional side (1-{len(additional_sides)}): ")) - 1
                    if additional_side_idx < 0 or additional_side_idx >= len(additional_sides):
                        raise ValueError("Invalid choice, please select a valid additional side.")
                    additional_side_choice = additional_sides[additional_side_idx]
                    break
                except ValueError as e:
                    print(e)
        else:
            additional_side_choice = None
    
    # Optional daily special
    daily_special = input(f"Would you like the Daily Special: {choices.get('Daily Special', 'None')}? (y/n): ").strip().lower()
    special = choices.get('Daily Special', '') if daily_special == 'y' else None
    
    # Customize meal
    customize = input(f"Do you want to customize your {main_choices[main_choice]} meal? (y/n): ").strip().lower()
    if customize == 'y':
        customization = input(f"How would you like to customize your {main_choices[main_choice]} meal?: ")
    else:
        customization = "No customization"
    
    return main_choices[main_choice], side_choices[side_choice], additional_side_choice, special, customization


def print_receipt(order_details_list):
    """Function to print the final receipt in a structured format."""
    print("\n---- Order Receipt ----")
    for idx, order_details in enumerate(order_details_list, 1):
        print(f"\nOrder #{idx}:")
        print(f"Main Course: {order_details['main']}")
        print(f"Side Dish: {order_details['side']}")
        if order_details['additional_side']:
            print(f"Additional Side: {order_details['additional_side']}")
        else:
            print("Additional Side: None")
        if order_details['special']:
            print(f"Daily Special: {order_details['special']}")
        else:
            print("Daily Special: None")
        print(f"Customization: {order_details['customization']}")
        print("------------------------")
    print("\nThank you for your order!")
    print("------------------------")

def confirmOrder(order_details):
    """Function to confirm the order with the user."""
    print("\nYour order details:")
    print("Main Course: ", order_details['main'])
    print("Side Dish: ", order_details['side'])
    print("Additional Side: ", order_details['additional_side'] if order_details['additional_side'] else "None")
    print("Daily Special: ", order_details['special'] if order_details['special'] else "None")
    print("Customization: ", order_details['customization'])
    
    # Print selected beverage if added
    if order_details.get('beverage'):
        print("Beverage: ", order_details['beverage'])

    is_correct = input("\nIs your order correct? (y/n): ").strip().lower()

    if is_correct == 'n':
        print("Let's redo your order.")
        return False  # User wants to change the order

    confirm = input("\nDo you want to confirm this order? (y/n): ").strip().lower()

    if confirm == 'y':
        print("Your order has been completed, thank you!")
        
        # Prompt user to add the order to favorites
        add_to_faves = input("Would you like to add this order to your favorites? (y/n): ").strip().lower()
        if add_to_faves == 'y':
            editFaves(order_details)

        return True  # Order is confirmed
    else:
        cancelOrder(order_details)
        return False  # Order is canceled

def cancelOrder(order_details):
    """Function to cancel the order."""
    print("\nYour order has been canceled.")
    # You can implement additional logic here if needed

def editFaves(order_details):
    """Function to add, edit, or delete from favorites."""
    favorites_file = 'favorites.json'
    
    # Load current favorites from file if exists
    if os.path.exists(favorites_file):
        try:
            with open(favorites_file, 'r') as f:
                favorites = json.load(f)
        except json.JSONDecodeError:
            print("Error reading the favorites file. It may be corrupted.")
            favorites = []
    else:
        favorites = []
    
    print("\nCurrent Favorites:")
    for idx, fave in enumerate(favorites, 1):
        print(f"{idx}. {fave['main']} with {fave['side']}")
    
    action = input("\nWhat would you like to do? (add/edit/delete): ").strip().lower()
    
    if action == 'add':
        favorites.append(order_details)
        print("Order added to favorites!")
    elif action == 'edit':
        fave_idx = None
        while fave_idx is None:
            try:
                fave_idx = int(input("Enter the number of the favorite to edit: ")) - 1
                if 0 <= fave_idx < len(favorites):
                    favorites[fave_idx] = order_details
                    print("Favorite updated!")
                else:
                    raise ValueError("Invalid choice.")
            except (ValueError, IndexError):
                print("Invalid choice.")
                fave_idx = None
    elif action == 'delete':
        fave_idx = None
        while fave_idx is None:
            try:
                fave_idx = int(input("Enter the number of the favorite to delete: ")) - 1
                if 0 <= fave_idx < len(favorites):
                    deleted = favorites.pop(fave_idx)
                    print(f"{deleted['main']} with {deleted['side']} has been deleted from favorites.")
                else:
                    raise ValueError("Invalid choice.")
            except (ValueError, IndexError):
                print("Invalid choice.")
                fave_idx = None
    
    # Save updated favorites back to file
    try:
        with open(favorites_file, 'w') as f:
            json.dump(favorites, f)
    except Exception as e:
        print(f"Error saving favorites: {e}")

def makeOrder():
    """Main function to create an order based on time of day."""
    # Get the current time
    now = datetime.datetime.now()
    current_time = now.strftime("%H:%M")

    # List to store all confirmed orders
    all_orders = []
    
    # Determine if it's breakfast or lunch time
    meal_type = None
    if "08:00" <= current_time <= "11:30":
        print("It's breakfast time!")
        day = now.strftime("%A")  # Get current day
        try:
            # Load the breakfast menu from breakfast.csv
            breakfast_menu = load_menu('breakfast.csv')
            if day in breakfast_menu:
                meal_type = 'breakfast'
                num_orders = int(input("How many breakfasts would you like to order? "))
                for i in range(num_orders):
                    print(f"\nOrder #{i+1}:")
                    size = input("Choose size (SML/MED/LRG): ").strip().upper()
                    while size not in ['SML', 'MED', 'LRG']:
                        print("Invalid size, please choose SML, MED, or LRG.")
                        size = input("Choose size (SML/MED/LRG): ").strip().upper()

                    main, side, additional_side, special, customization = get_meal_choices(breakfast_menu, day)
                    beverage, beverage_price = get_beverage_choice(meal_type)
                    
                    # Confirm the order details
                    order = {
                        'main': main,
                        'side': side,
                        'additional_side': additional_side,
                        'special': special,
                        'customization': customization,
                        'size': size,
                        'beverage': beverage,
                        'beverage_price': beverage_price
                    }
                    
                    # Confirm and finalize the order
                    if confirmOrder(order):
                        all_orders.append(order)  # Add confirmed order to the list
                    else:
                        print("Let's redo your order.")
                        makeOrder()  # Allow the user to redo the order
                        return  # Exit the current order flow

                genReceipt(all_orders, meal_type)
            else:
                print(f"No breakfast menu found for {day}.")
        except FileNotFoundError:
            print("The breakfast menu file 'breakfast.csv' is missing.")
    
    elif "11:30" <= current_time <= "18:00":
        print("It's lunch time!")
        day = now.strftime("%A")  # Get current day
        try:
            # Load the lunch menu from lunch.csv
            lunch_menu = load_menu('lunch.csv')
            if day in lunch_menu:
                meal_type = 'lunch'
                num_orders = int(input("How many lunch orders would you like? "))
                for i in range(num_orders):
                    print(f"\nOrder #{i+1}:")
                    size = input("Choose size (SML/MED/LRG): ").strip().upper()
                    while size not in ['SML', 'MED', 'LRG']:
                        print("Invalid size, please choose SML, MED, or LRG.")
                        size = input("Choose size (SML/MED/LRG): ").strip().upper()

                    main, side, additional_side, special, customization = get_meal_choices(lunch_menu, day, is_lunch_time=True)
                    beverage, beverage_price = get_beverage_choice(meal_type)
                    
                    # Confirm the order details
                    order = {
                        'main': main,
                        'side': side,
                        'additional_side': additional_side,
                        'special': special,
                        'customization': customization,
                        'size': size,
                        'beverage': beverage,
                        'beverage_price': beverage_price
                    }
                    
                    # Confirm and finalize the order
                    if confirmOrder(order):
                        all_orders.append(order)  # Add confirmed order to the list
                    else:
                        print("Let's redo your order.")
                        makeOrder()  # Allow the user to redo the order
                        return  # Exit the current order flow

                genReceipt(all_orders, meal_type)
            else:
                print(f"No lunch menu found for {day}.")
        except FileNotFoundError:
            print("The lunch menu file 'lunch.csv' is missing.")
    
    else:
        print("It's neither breakfast nor lunch time. Please try again later.")



# Global file to track receipt numbers and cashed receipts
RECEIPT_FILE = "receipts.json"
RECEIPT_NUMBER_FILE = "receipt_number.txt"

def load_receipt_number():
    """Load the last used receipt number, starting at 00000000."""
    if os.path.exists(RECEIPT_NUMBER_FILE):
        with open(RECEIPT_NUMBER_FILE, 'r') as f:
            return int(f.read().strip())
    return 0  # Start from 0 if no file exists

def save_receipt_number(receipt_number):
    """Save the new receipt number to a file."""
    with open(RECEIPT_NUMBER_FILE, 'w') as f:
        f.write(str(receipt_number))

def load_cashed_receipts():
    """Load all previously cashed receipts from a file."""
    if os.path.exists(RECEIPT_FILE):
        with open(RECEIPT_FILE, 'r') as f:
            return json.load(f)
    return []  # Return an empty list if no receipts file exists

def save_cashed_receipts(cashed_receipts):
    """Save all cashed receipts to a file."""
    with open(RECEIPT_FILE, 'w') as f:
        json.dump(cashed_receipts, f, indent=4)

def genReceipt(all_orders, meal_type): 
    """
    Generate the receipt with cost calculation for all confirmed orders.
    :param all_orders: List of confirmed orders
    :param meal_type: 'breakfast' or 'lunch' to determine pricing
    """
    # Get the next receipt number and format it to 8 digits
    receipt_number = load_receipt_number()
    formatted_receipt_number = f"{receipt_number:08d}"

    total_cost = 0

    # Meal size price mappings
    size_prices = {
        'breakfast': {'SML': 500, 'MED': 650, 'LRG': 750},
        'lunch': {'SML': 700, 'MED': 800, 'LRG': 900}
    }
    special_cost = 250 if meal_type == 'breakfast' else 500

    # Beverage price mappings
    beverage_prices = {
        'breakfast': {'Tea': 150, 'Coffee': 150, 'Orange Juice': 200, 'Water': 100},
        'lunch': {'Soda': 150, 'Fruit Juice': 250, 'Iced Tea': 200, 'Water': 100}
    }

    # Format for alignment
    width = 40  # Adjust as necessary for alignment
    print("\n---- Order Receipt ----")
    print(f"Receipt Number: {formatted_receipt_number}")
    for idx, order in enumerate(all_orders, 1):
        print(f"\nOrder #{idx}:")
        item_total = 0

        # Main Course
        main_cost = size_prices[meal_type][order['size']]
        item_total += main_cost
        order['main_price'] = main_cost  # Save the price in the order
        print(f"Main Course ({order['size']}): {order['main']}".ljust(width) + f"${main_cost:.2f}")

        # Side Dish
        order['side_price'] = 0  # Assuming no side price, adjust if necessary
        print(f"Side Dish: {order['side']}".ljust(width) + "$0.00")

        # Additional Side
        if order['additional_side']:
            order['additional_side_price'] = 0  # Adjust if additional side has a cost
            print(f"Additional Side: {order['additional_side']}".ljust(width) + "$0.00")
        else:
            order['additional_side_price'] = 0

        # Daily Special
        if order['special']:
            order['special_cost'] = special_cost
            item_total += special_cost
            print(f"Daily Special: {order['special']}".ljust(width) + f"${special_cost:.2f}")
        else:
            order['special_cost'] = 0
            print("Daily Special: None".ljust(width) + "$0.00")

        # Customization
        order['customization_price'] = 0  # No customization cost in this case
        print(f"Customization: {order['customization']}".ljust(width) + "$0.00")

        # Beverage
        if order['beverage']:
            beverage_price = beverage_prices[meal_type].get(order['beverage'], 0)
            order['beverage_price'] = beverage_price
            item_total += beverage_price
            print(f"Beverage: {order['beverage']}".ljust(width) + f"${beverage_price:.2f}")
        else:
            order['beverage_price'] = 0
            print("Beverage: None".ljust(width) + "$0.00")

        # Final order total for this order
        print(f"Order Total:".ljust(width) + f"${item_total:.2f}")
        total_cost += item_total  # Add to the total cost for all orders

    # Print the final receipt
    print("\n" + "-" * (width + 10))
    print(f"Total:".rjust(width) + f"${total_cost:.2f}")
    print("-" * (width + 10))
    print("\n---- Thank You! ----")

    # Save the current receipt in the cashed receipts list
    cashed_receipts = load_cashed_receipts()
    receipt = {
        'receipt_number': formatted_receipt_number,
        'orders': all_orders,  # Now `orders` contain prices
        'total_cost': total_cost
    }
    cashed_receipts.append(receipt)
    save_cashed_receipts(cashed_receipts)

    # Increment and save the new receipt number
    save_receipt_number(receipt_number + 1)




def get_beverage_choice(meal_type):
    """Function to get beverage choice based on meal time."""
    if meal_type == 'breakfast':
        beverages = ['Tea', 'Coffee', 'Orange Juice', 'Water']
        prices = {'Tea': 150, 'Coffee': 150, 'Orange Juice': 200, 'Water': 100}
    elif meal_type == 'lunch':
        beverages = ['Soda', 'Fruit Juice', 'Iced Tea', 'Water']
        prices = {'Soda': 150, 'Fruit Juice': 250, 'Iced Tea': 200, 'Water': 100}
    else:
        return None, 0  # Return None and price 0 if meal_type is invalid
    
    print("\nAvailable Beverages:")
    for idx, beverage in enumerate(beverages, 1):
        print(f"{idx}. {beverage} - ${prices[beverage]}")

    choice = None
    while choice is None:
        try:
            choice = int(input(f"Choose your beverage (1-{len(beverages)}), or 0 for none: ")) - 1
            if choice == -1:
                return None, 0  # Return None and price 0 if no beverage is chosen
            elif 0 <= choice < len(beverages):
                selected_beverage = beverages[choice]
                return selected_beverage, prices[selected_beverage]
            else:
                raise ValueError("Invalid choice. Please try again.")
        except ValueError as e:
            print(e)
            choice = None


def viewFaves():
    """View the list of favorite orders."""
    favorites_file = 'favorites.json'
    
    # Check if the favorites file exists
    if not os.path.exists(favorites_file):
        print("\nNo favorites found.")
        return

    try:
        with open(favorites_file, 'r') as f:
            favorites = json.load(f)
    except json.JSONDecodeError:
        print("Error reading the favorites file. It may be corrupted.")
        return

    if not favorites:
        print("\nNo favorites found.")
        return

    print("\n---- Favorite Orders ----")
    for idx, favorite in enumerate(favorites, 1):
        print(f"\nFavorite #{idx}:")
        print(f"Main Course: {favorite['main']}")
        print(f"Side Dish: {favorite['side']}")
        print(f"Additional Side: {favorite.get('additional_side', 'None')}")
        print(f"Daily Special: {favorite.get('special', 'None')}")
        print(f"Customization: {favorite.get('customization', 'No customization')}")
        if favorite.get('beverage'):
            print(f"Beverage: {favorite['beverage']}")

    # Prompt for user action
    action = input("\nWould you like to (edit/delete/place) a favorite, or go back? (edit/delete/place/back): ").strip().lower()
    
    if action in ['edit', 'delete', 'place']:
        favorite_idx = None
        while favorite_idx is None:
            try:
                favorite_idx = int(input("Enter the number of the favorite to modify: ")) - 1
                if 0 <= favorite_idx < len(favorites):
                    if action == 'edit':
                        editFaves(favorites[favorite_idx])  # Edit selected favorite
                    elif action == 'delete':
                        deleted = favorites.pop(favorite_idx)
                        print(f"Favorite deleted: {deleted['main']} with {deleted['side']}")
                        with open(favorites_file, 'w') as f:
                            json.dump(favorites, f, indent=4)  # Save updated favorites
                    elif action == 'place':
                        print("Placing order from favorites...")
                        confirmOrder(favorites[favorite_idx])  # Reuse `confirmOrder` for placement
                else:
                    raise ValueError("Invalid choice.")
            except (ValueError, IndexError):
                print("Invalid input. Please try again.")
                favorite_idx = None
    elif action == 'back':
        return
    else:
        print("Invalid action. Returning to main menu.")


#DELIVERY FUNCTIONALITY

def requestDelivery():
    """Handle the process of requesting delivery for an order."""
    # Get current time
    order_time = datetime.datetime.now()
    print("\n--- Delivery Request ---")
    
    # Get delivery details from user
    address = input("Enter your delivery address: ").strip()
    phone = input("Enter your phone number: ").strip()
    email = input("Enter your email address: ").strip()

    # Show order summary for confirmation
    print("\nPlease review your delivery details:")
    print(f"Address: {address}")
    print(f"Phone: {phone}")
    print(f"Email: {email}")
    
    confirm_delivery = input("Would you like to confirm the delivery? (y/n): ").strip().lower()
    
    if confirm_delivery == 'y':
        # Proceed with delivery confirmation
        delivery_details = {
            "address": address,
            "phone": phone,
            "email": email,
            "order_time": order_time.strftime("%Y-%m-%d %H:%M:%S")
        }
        
        # Save the delivery details to a mock file (simulating confirmation)
        save_delivery_details(delivery_details)
        
        # Simulate sending a confirmation email (this would normally be an actual email function)
        print(f"\nDelivery has been confirmed!")
        
    else:
        print("Delivery request canceled.")
        return  # Exit if delivery is not confirmed
    

def save_delivery_details(details):
    """Mock function to save delivery details."""
    # In a real system, this would save the details to a database or log file.
    with open("delivery_requests.json", "a") as file:
        json.dump(details, file)
        file.write("\n")  # Save each entry on a new line for readability


def allow_cancellation(order_time):
    """Allow cancellation of the delivery within a 20-minute window."""
    # Calculate time window (20 minutes from order time)
    cancel_time_limit = order_time + datetime.timedelta(minutes=20)
    print(f"\nYou can cancel your delivery up to {cancel_time_limit.strftime('%Y-%m-%d %H:%M:%S')}.")

    # Ask the user if they want to cancel within the 20-minute time frame
    cancel_delivery_choice = input("Do you want to cancel the delivery within 20 minutes? (y/n): ").strip().lower()

    # Check if it's within the cancel window
    current_time = datetime.datetime.now()
    if current_time <= cancel_time_limit and cancel_delivery_choice == 'y':
        cancel_delivery()  # Call the cancel delivery function
    elif current_time > cancel_time_limit:
        print("\nSorry, the 20-minute cancellation window has expired.")
    else:
        print("\nDelivery not canceled.")

def cancel_delivery():
    """Cancel the delivery based on receipt number."""
    print("\n--- Cancel Delivery ---")
    
    # Prompt user for receipt number to cancel
    receipt_number = input("Please enter your receipt number to cancel the delivery: ").strip()

    # Load the list of receipts from the receipts.json file
    try:
        with open("receipts.json", "r") as file:
            receipts = json.load(file)
    except (FileNotFoundError, json.JSONDecodeError) as e:
        print(f"Error loading receipts: {e}")
        return

    # Check if the receipt number exists in the list of receipts
    receipt_found = False
    for receipt in receipts:
        if receipt["receipt_number"] == receipt_number:
            receipt_found = True
            break

    if receipt_found:
        # Simulate canceling the delivery (remove the receipt from the delivery list or mark it as canceled)
        print(f"Delivery for receipt number {receipt_number} has been canceled successfully.")
        
        # Optional: Here, you could update the `receipts.json` to reflect the cancellation
        # For example, you can add a "status": "canceled" field to the matching receipt:
        for receipt in receipts:
            if receipt["receipt_number"] == receipt_number:
                receipt["status"] = "canceled"
        
        # Save the updated receipt list back to `receipts.json`
        with open("receipts.json", "w") as file:
            json.dump(receipts, file, indent=4)
        
    else:
        print(f"The receipt number {receipt_number} is invalid or not found. Please check and try again.")



def confirmOrder(order_details):
    """Function to confirm the order with the user."""
    print("\nYour order details:")
    print("Main Course: ", order_details['main'])
    print("Side Dish: ", order_details['side'])
    print("Additional Side: ", order_details['additional_side'] if order_details['additional_side'] else "None")
    print("Daily Special: ", order_details['special'] if order_details['special'] else "None")
    print("Customization: ", order_details['customization'])
    
    # Print selected beverage if added
    if order_details.get('beverage'):
        print("Beverage: ", order_details['beverage'])

    is_correct = input("\nIs your order correct? (y/n): ").strip().lower()

    if is_correct == 'n':
        print("Let's redo your order.")
        return False  # User wants to change the order

    confirm = input("\nDo you want to confirm this order? (y/n): ").strip().lower()

    if confirm == 'y':
        print("Your order has been completed, thank you!")
        
        # Prompt user to add the order to favorites
        add_to_faves = input("Would you like to add this order to your favorites? (y/n): ").strip().lower()
        if add_to_faves == 'y':
            editFaves(order_details)
        
        # After confirming the order, ask if they want delivery or pickup
        delivery_choice = input("Would you like delivery or pickup? (Enter 'delivery' or 'pickup'): ").strip().lower()
        
        if delivery_choice == 'delivery':
            requestDelivery()  # Trigger the delivery request function
        else:
            print("Thank you! Your pickup order has been confirmed.")
        return True  # Order is confirmed
    else:
        cancelOrder(order_details)
        return False  # Order is canceled

# Call the main menu function
mainMenu()
