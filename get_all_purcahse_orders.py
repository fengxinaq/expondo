import requests
import json
import configparser

config = configparser.ConfigParser()
config.read('config.ini')

instance_address = r'https://expondo-test.coupahost.com/'
purchase_orders_api_url = f'{instance_address}/api/purchase_orders'

api_headers = {
    'Authorization': f'Bearer {config['database']['ACCESS_TOKEN']}',
    'Accept': 'application/json' 
}

params = {
    # 'id':7654
    # 'status': 'issued', # 示例：只获取已发行的采购订单 [6]
    'updated-at[gt]': '2025-01-01T00:00:00', # 示例：获取自某个日期后更新的订单 [5]
    # 'limit': 10, # 示例：限制返回数量
    # 'offset': 0 # 示例：分页查询
}

try:
    response = requests.get(purchase_orders_api_url,headers=api_headers,params=params)
    response.raise_for_status()

    if response.status_code == 200:
        orders = response.json()  # 解析JSON响应
        with open('orders.json', 'w', encoding='utf-8') as f:
            json.dump(orders, f, ensure_ascii=False, indent=4)  # 写入文件，并格式化为可读的JSON格式

        print("Orders have been successfully written to orders.json")
    else:
        print(f"Failed to retrieve orders: {response.status_code} - {response.text}")

except requests.exceptions.RequestException as e:
    print(f"An error occurred: {e}")
