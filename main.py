import os
import json
import datetime
from telethon.sync import TelegramClient
from telethon.tl.types import User, Channel, Chat

CONFIG_PATH = '/app/data/config.json'

def save_config(config):
    """Saves the configuration to a JSON file."""
    try:
        with open(CONFIG_PATH, 'w') as f:
            json.dump(config, f, indent=4)
        print(f"Configuration saved to {CONFIG_PATH}")
    except Exception as e:
        print(f"Failed to save config: {e}")

def load_config():
    """Loads configuration if it exists."""
    if os.path.exists(CONFIG_PATH):
        try:
            with open(CONFIG_PATH, 'r') as f:
                return json.load(f)
        except Exception:
            return None
    return None

def get_date_input(prompt_text, default_val=None):
    """
    Helper to get date input.
    If input is empty, returns default_val.
    """
    default_str = default_val.strftime('%Y-%m-%d') if default_val else "Auto"
    
    while True:
        date_str = input(f"{prompt_text} [{default_str}]: ").strip()
        
        if not date_str:
            return default_val
            
        try:
            return datetime.datetime.strptime(date_str, '%Y-%m-%d')
        except ValueError:
            print("Invalid format. Please use YYYY-MM-DD.")

def main():
    print("--- Telegram Chat History Downloader ---")
    
    # 1. Configuration Loading
    config = load_config()
    use_saved = False
    
    if config:
        print("\nFound saved settings:")
        print(f"API ID: {config.get('api_id')}")
        print(f"Target: {config.get('target')}")
        print(f"Start Date: {config.get('start_date_str')}")
        print(f"End Date: {config.get('end_date_str')}")
        
        ans = input("Use these settings? (y/n) [y]: ").lower()
        if ans == '' or ans == 'y':
            use_saved = True

    # 2. Data Collection (if not using saved)
    if use_saved:
        api_id = config.get('api_id')
        api_hash = config.get('api_hash')
        target = config.get('target')
        # Re-parse dates from string to object
        start_date = datetime.datetime.strptime(config.get('start_date_str'), '%Y-%m-%d')
        end_date = datetime.datetime.strptime(config.get('end_date_str'), '%Y-%m-%d')
        # Recalculate 'now' if end_date was 'today' in previous run? 
        # User requested to load *saved* data, so we load exact dates saved.
        # But we set hours for end_date to end of day.
        end_date = end_date.replace(hour=23, minute=59, second=59)
    else:
        # Creds
        api_id = os.environ.get('TG_API_ID') or input("Enter API ID: ")
        api_hash = os.environ.get('TG_API_HASH') or input("Enter API HASH: ")
        
        try:
            api_id = int(api_id)
        except ValueError:
            print("Error: API ID must be a number.")
            return

        # Connect now to ensure auth before asking other details
        session_name = '/app/data/anon'
        client = TelegramClient(session_name, api_id, api_hash)
        client.start()

        # Target
        target_input = input("Enter Chat Username, Invite Link or ID: ")
        target = target_input
        # Try to convert to int if it looks like an ID
        try:
            if target_input.startswith('-'):
                if target_input[1:].isdigit():
                    target = int(target_input)
            elif target_input.isdigit():
                target = int(target_input)
        except ValueError:
            pass

        # Dates
        print("\nDefine the date range.")
        # Default start: Telegram founded ~2013.
        default_start = datetime.datetime(2013, 1, 1)
        start_date = get_date_input("Start Date (oldest)", default_start)
        
        # Default end: Now
        default_end = datetime.datetime.now()
        end_date = get_date_input("End Date (newest)", default_end)
        
        # Adjust end_date to end of day
        end_date = end_date.replace(hour=23, minute=59, second=59)

        # Save config
        new_config = {
            'api_id': api_id,
            'api_hash': api_hash,
            'target': target_input, # Save string representation
            'start_date_str': start_date.strftime('%Y-%m-%d'),
            'end_date_str': end_date.strftime('%Y-%m-%d')
        }
        save_config(new_config)

    # 3. Execution
    # Ensure client is created if we loaded from config
    if use_saved:
        session_name = '/app/data/anon'
        client = TelegramClient(session_name, api_id, api_hash)
    
    with client:
        print(f"\nFetching messages from {target}...")
        print(f"Range: {start_date} -> {end_date}")
        print("Output Format: Sender: Message")
        print("-" * 50)

        try:
            message_count = 0
            
            for message in client.iter_messages(target):
                msg_date = message.date.replace(tzinfo=None)
                
                if msg_date > end_date:
                    continue
                
                if msg_date < start_date:
                    break
                
                sender = message.sender
                sender_name = "Unknown"
                
                if sender:
                    if isinstance(sender, User):
                        sender_name = f"{sender.first_name or ''} {sender.last_name or ''}".strip()
                    elif isinstance(sender, (Channel, Chat)):
                        sender_name = sender.title
                
                msg_content = message.text or "[Non-text content]"
                
                # Simple clean output
                print(f"{sender_name}: {msg_content}")
                message_count += 1
                
            print("-" * 50)
            print(f"Total messages found: {message_count}")

        except Exception as e:
            print(f"An error occurred: {e}")

if __name__ == '__main__':
    main()