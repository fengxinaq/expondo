import requests
import json
import configparser

# Replace with your Coupa instance URL and access token
config = configparser.ConfigParser()
config.read('config.ini')

instance_address = r'https://expondo.coupahost.com/'
url = f'{instance_address}/api/suppliers'

# Set the headers for authentication
headers = {
    'Authorization': f'Bearer {config['database']['ACCESS_TOKEN']}',
    'Accept': 'application/json'
}


try:
# Make the GET request to Coupa API
    response = requests.get(url, headers=headers)
    response.raise_for_status()

# Check response status and process data
    if response.status_code == 200:
        suppliers = response.json()
        with open('suppliers.json', 'w', encoding='utf-8') as f:
            json.dump(suppliers, f, ensure_ascii=False, indent=4)  # 写入文件，并格式化为可读的JSON格式

        print("suppliers have been successfully written to suppliers.json")
    else:
        print(f"Failed to retrieve orders: {response.status_code} - {response.text}")
except:
    print(f"Error retrieving suppliers: {response.status_code} - {response.text}")

