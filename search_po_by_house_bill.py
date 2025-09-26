import requests
import json
import os

def search_coupa_po_by_custom_field(coupa_instance_url, access_token, house_bill_number):
    """
    Searches for Coupa Purchase Orders by a specific 'House Bill Number' custom field.

    Args:
        coupa_instance_url (str): The base URL of your Coupa instance (e.g., 'https://yourcompany.coupahost.com').
        access_token (str): Your Coupa API Access Token (Bearer token).
        house_bill_number (str): The 'House Bill Number' to search for.

    Returns:
        list: A list of dictionaries, each representing a Purchase Order found.
              Returns an empty list if no POs are found or an error occurs.
    """
    headers = {
        'Authorization': f'Bearer {access_token}',
        'Accept': 'application/json',
        'Content-Type': 'application/json'
    }

    query_param = f'custom_fields[house_bill_number]={house_bill_number}'
    url = f'{coupa_instance_url}/api/purchase_orders?{query_param}'

    found_pos = []
    offset = 0
    limit = 50

    while True:
        paginated_url = f'{url}&offset={offset}'
        print(f"Searching URL: {paginated_url}")
        try:
            response = requests.get(paginated_url, headers=headers)
            response.raise_for_status()  # Raise an exception for HTTP errors (4xx or 5xx)

            data = response.json()

            if not data:
                break

            for po_data in data:
                found_pos.append(po_data)
            
            if len(data) < limit:
                break
            
            offset += limit

        except requests.exceptions.RequestException as e:
            print(f"An error occurred during the API request: {e}")
            return []
        except json.JSONDecodeError as e:
            print(f"Error parsing JSON response: {e}")
            print(f"Response content: {response.text}")
            return []

    return found_pos

if __name__ == '__main__':
    # --- Configuration (REPLACE WITH YOUR ACTUAL VALUES) ---
    COUPA_INSTANCE_URL = 'https://expondo-test.coupahost.com'
    COUPA_ACCESS_TOKEN = 'eyJ0eXAiOiJhdCtKV1QiLCJhbGciOiJSUzI1NiIsImtpZCI6IjRmOjMzOmI3OmY3OjVmOjg4OjQ3OmRhOjAzOmVmOjkzOjQ1OmU5OmNjOmZiOjg3In0.eyJpc3MiOiJodHRwczovL2V4cG9uZG8tdGVzdC5jb3VwYWhvc3QuY29tIiwiaWF0IjoxNzU4MDAxMjkzLCJleHAiOjE3NTgwODc2OTMsInN1YiI6IjBmZDAzZjk5ZjVlNGQ5YzJiYjZlZjUzZTYyMzBhNjYzIiwianRpIjoiYWQ3ZTlmYWEtZWI4OC00NDg3LThlYWItOTMwODc1ZTg3YWZkIiwiY2xpZW50X2lkIjoiMGZkMDNmOTlmNWU0ZDljMmJiNmVmNTNlNjIzMGE2NjMiLCJzY29wZSI6ImNvcmUucHVyY2hhc2Vfb3JkZXJfY2hhbmdlLmFzc2lnbm1lbnQucmVhZCBjb3JlLnB1cmNoYXNlX29yZGVyX2NoYW5nZS5hc3NpZ25tZW50LndyaXRlIGNvcmUucHVyY2hhc2Vfb3JkZXJfY2hhbmdlLnJlYWQgY29yZS5wdXJjaGFzZV9vcmRlcl9jaGFuZ2Uud3JpdGUgY29yZS5wdXJjaGFzZV9vcmRlcl9vbmx5LnJlYWQgY29yZS5wdXJjaGFzZV9vcmRlcl9vbmx5LndyaXRlIGNvcmUucHVyY2hhc2Vfb3JkZXIuYXNzaWdubWVudC5yZWFkIGNvcmUucHVyY2hhc2Vfb3JkZXIuYXNzaWdubWVudC53cml0ZSBjb3JlLnB1cmNoYXNlX29yZGVyLnJlYWQgY29yZS5wdXJjaGFzZV9vcmRlci53cml0ZSIsImF1ZCI6WyJjb3JlIl19.LaoxKDjsZqd36CfBFINVNrIctX1oRw71_bmDMwJdv4OVjqsZewm4tI4k18Y_g265KXWWbV2puS4UzDkLoTCkMbTL5AiudS65DBaJeKO2Nobo14LaLC65gy1qrPp-CuQdEqciv1TzdwgIQI1LQ2wLEaUobL93ND66gf1IwOfbEBjf_C9o7CzDiuZEwXMnly5uqpgHjpFadd5TT8CG44R_gUI52JOiJwf_uvIy24uwrEPGxZWeXpXvqB53ersAy5Z42y96z08LjejHYwEqdfwdk9JuKiP10r3brqMggcrGxk1cJ5Q-MroV24ZhI414VEh5bLKOxWiyVE5oxqAcKRZ9BA'
    TARGET_HOUSE_BILL_NUMBER = 'CANB18954'
    # -------------------------------------------------------

    if 'yourcompany.coupahost.com' in COUPA_INSTANCE_URL or 'YOUR_ACCESS_TOKEN_HERE' in COUPA_ACCESS_TOKEN:
        print("Please update COUPA_INSTANCE_URL and COUPA_ACCESS_TOKEN with your actual Coupa instance details and Access Token.")
    else:
        print(f"Searching for Purchase Orders with House Bill Number: {TARGET_HOUSE_BILL_NUMBER}")
        purchase_orders = search_coupa_po_by_custom_field(COUPA_INSTANCE_URL, COUPA_ACCESS_TOKEN, TARGET_HOUSE_BILL_NUMBER)

        if purchase_orders:
            print(f"Found {len(purchase_orders)} Purchase Order(s):")
            for po in purchase_orders:
                print("--------------------------------------------------")
                for key, value in po.items():
                    print(f"{key}: {value}")
                print("--------------------------------------------------")
            
            # Save the results to a JSON file
            script_dir = os.path.dirname(os.path.abspath(__file__))
            output_filename = os.path.join(script_dir, f"{TARGET_HOUSE_BILL_NUMBER}.json")
            
            try:
                with open(output_filename, 'w', encoding='utf-8') as f:
                    json.dump(purchase_orders, f, ensure_ascii=False, indent=4)
                print(f"Successfully saved Purchase Order data to {output_filename}")
            except IOError as e:
                print(f"Error saving data to file {output_filename}: {e}")
        else:
            print("No Purchase Orders found with the specified House Bill Number, or an error occurred.")
