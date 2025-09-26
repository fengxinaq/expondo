import requests
import json
import configparser
from datetime import datetime

config = configparser.ConfigParser()
config.read('/Users/fengxin/Documents/config_test.ini')

instance_address = r'https://expondo-test.coupahost.com/'
purchase_orders_change_url = f'{instance_address}/api/purchase_orders'

api_headers = {
    'Authorization': f'Bearer {config['database']['ACCESS_TOKEN']}',
    'Accept': 'application/json',
    'Content': 'application/json'
}

po_data = {
    "purchase-order": {
        "po-number": f"PO-{datetime.now().strftime('%Y%m%d%H%M%S')}",  # 动态生成PO编号
        "supplier": {
            "id": "DHL"  # 替换为实际的供应商ID
        },
        "currency": {
            "code": "USD"  # 货币代码
        },
        "status": "draft",  # 状态
        "order-lines": [
            {
                "line-num": 1,
                "description": "Product Item 1",
                "quantity": 10,
                "price": {
                    "amount": 100.0,
                    "currency": {
                        "code": "USD"
                    }
                },
                "account": {
                    "code": "6000-6100"  # 替换为实际的会计科目代码
                }
            },
            {
                "line-num": 2,
                "description": "Product Item 2",
                "quantity": 5,
                "price": {
                    "amount": 50.0,
                    "currency": {
                        "code": "USD"
                    }
                },
                "account": {
                    "code": "6000-6101"  # 替换为实际的会计科目代码
                }
            }
        ]
    }
}

try:
    response = requests.post(purchase_orders_change_url, headers=api_headers, json=po_data)
    
    # 检查响应状态
    if response.status_code == 201:
        print("采购订单创建成功！", response.json())
    else:
        print("创建采购订单失败:", response.status_code, response.text)
except Exception as e:
    print("发生错误:", str(e))
