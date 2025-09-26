import requests
import configparser

config = configparser.ConfigParser()
config.read('/Users/fengxin/Documents/config_test.ini')
# 你的变量
instance_address = 'expondo-test.coupahost.com'  # 例如 'api.coupa.com'
client_id = config['database']['user_id']
client_secret = config['database']['password']

scope = "core.purchase_order_change.assignment.read core.purchase_order_change.assignment.write core.purchase_order_change.read core.purchase_order_change.write core.purchase_order_only.read core.purchase_order_only.write core.purchase_order.assignment.read core.purchase_order.assignment.write core.purchase_order.read core.purchase_order.write"
# 注意：scope文本间用“空格”分隔，不要用逗号

url = f'https://{instance_address}/oauth2/token'

headers = {
    'Content-Type': 'application/x-www-form-urlencoded'
}

data = {
    'client_id': client_id,
    'grant_type': 'client_credentials',
    'scope': scope,
    'client_secret': client_secret
}

response = requests.post(url, headers=headers, data=data)

print(response.json()['access_token'])
config['database']['ACCESS_TOKEN'] = response.json()['access_token']
with open('/Users/fengxin/Documents/config_test.ini', 'w') as configfile:
    config.write(configfile)
