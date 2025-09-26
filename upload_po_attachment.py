import requests
import json
import os

def upload_attachment_to_po(coupa_instance_url, access_token, purchase_order_id, pdf_file_path, custom_field_name):
    """
    Uploads a PDF attachment to a Coupa Purchase Order and updates a specified custom field
    with the attachment's URL.

    Args:
        coupa_instance_url (str): The base URL of your Coupa instance.
        access_token (str): Your Coupa API Access Token (Bearer token).
        purchase_order_id (str): The internal Coupa ID of the Purchase Order.
        pdf_file_path (str): The absolute path to the PDF file to upload.
        custom_field_name (str): The technical name of the custom field to update (e.g., 'custom_fields[order_confirmation_proforma_invoice]').

    Returns:
        bool: True if the attachment was uploaded and the PO updated successfully, False otherwise.
    """

    headers = {
        'Authorization': f'Bearer {access_token}',
        'Accept': 'application/json',
    }

    # --- Step 1: Upload the attachment ---
    upload_url = f'{coupa_instance_url}/api/purchase_orders/{purchase_order_id}/attachments'
    
    if not os.path.exists(pdf_file_path):
        print(f"Error: PDF file not found at {pdf_file_path}")
        return False

    try:
        with open(pdf_file_path, 'rb') as f:
            files = {'attachment[file]': (os.path.basename(pdf_file_path), f, 'application/pdf')}
            print(f"Uploading attachment to {upload_url}...")
            response = requests.post(upload_url, headers=headers, files=files)
            response.raise_for_status()  # Raise an exception for HTTP errors (4xx or 5xx)

        attachment_data = response.json()
        print("Attachment uploaded successfully.")
        # Coupa API typically returns a list of attachments, even for a single upload
        # We assume the first item in the list is our newly uploaded attachment
        if attachment_data and isinstance(attachment_data, list) and len(attachment_data) > 0:
            attachment_id = attachment_data[0].get('id')
            attachment_url = attachment_data[0].get('url') # Coupa might provide a direct URL
            print(f"Uploaded Attachment ID: {attachment_id}, URL: {attachment_url}")
        else:
            print("Error: Could not retrieve attachment ID or URL from upload response.")
            print(f"Response content: {response.text}")
            return False

    except requests.exceptions.RequestException as e:
        print(f"An error occurred during attachment upload: {e}")
        if response is not None:
            print(f"Response status code: {response.status_code}")
            print(f"Response content: {response.text}")
        return False
    except json.JSONDecodeError as e:
        print(f"Error parsing JSON response from attachment upload: {e}")
        print(f"Response content: {response.text}")
        return False

    # --- Step 2: Update the Purchase Order's custom field with the attachment URL ---
    # Assuming the custom field stores the URL of the attachment.
    # If it stores the ID, adjust the payload accordingly.
    update_po_url = f'{coupa_instance_url}/api/purchase_orders/{purchase_order_id}'
    
    # The payload structure for updating custom fields can vary. 
    # A common pattern is {'custom_fields': {'your_custom_field_name': 'value'}}
    # Or sometimes the custom field name directly in the payload if it's a top-level field.
    # We'll use the nested 'custom_fields' approach as it's more robust.
    
    # Extract the actual custom field name from the full path if it's like 'custom_fields[field_name]'
    field_key = custom_field_name
    if '[' in custom_field_name and ']' in custom_field_name:
        field_key = custom_field_name.split('[')[1].split(']')[0]

    payload = {
        'purchase-order': {
            'custom_fields': {
                field_key: attachment_url # Store the URL in the custom field
            }
        }
    }

    # Headers for updating PO (Content-Type for JSON payload)
    update_headers = {
        'Authorization': f'Bearer {access_token}',
        'Accept': 'application/json',
        'Content-Type': 'application/json'
    }

    try:
        print(f"Updating Purchase Order {purchase_order_id} custom field '{custom_field_name}' with attachment URL...")
        response = requests.put(update_po_url, headers=update_headers, data=json.dumps(payload))
        response.raise_for_status()  # Raise an exception for HTTP errors (4xx or 5xx)

        print(f"Purchase Order {purchase_order_id} updated successfully with attachment URL in '{custom_field_name}'.")
        return True

    except requests.exceptions.RequestException as e:
        print(f"An error occurred during Purchase Order update: {e}")
        if response is not None:
            print(f"Response status code: {response.status_code}")
            print(f"Response content: {response.text}")
        return False

if __name__ == '__main__':
    # --- Configuration (REPLACE WITH YOUR ACTUAL VALUES) ---
    COUPA_INSTANCE_URL = 'https://expondo-test.coupahost.com'  # e.g., 'https://mycompany.coupahost.com'
    COUPA_ACCESS_TOKEN = 'eyJ0eXAiOiJhdCtKV1QiLCJhbGciOiJSUzI1NiIsImtpZCI6IjRmOjMzOmI3OmY3OjVmOjg4OjQ3OmRhOjAzOmVmOjkzOjQ1OmU5OmNjOmZiOjg3In0.eyJpc3MiOiJodHRwczovL2V4cG9uZG8tdGVzdC5jb3VwYWhvc3QuY29tIiwiaWF0IjoxNzU4MDAxMjkzLCJleHAiOjE3NTgwODc2OTMsInN1YiI6IjBmZDAzZjk5ZjVlNGQ5YzJiYjZlZjUzZTYyMzBhNjYzIiwianRpIjoiYWQ3ZTlmYWEtZWI4OC00NDg3LThlYWItOTMwODc1ZTg3YWZkIiwiY2xpZW50X2lkIjoiMGZkMDNmOTlmNWU0ZDljMmJiNmVmNTNlNjIzMGE2NjMiLCJzY29wZSI6ImNvcmUucHVyY2hhc2Vfb3JkZXJfY2hhbmdlLmFzc2lnbm1lbnQucmVhZCBjb3JlLnB1cmNoYXNlX29yZGVyX2NoYW5nZS5hc3NpZ25tZW50LndyaXRlIGNvcmUucHVyY2hhc2Vfb3JkZXJfY2hhbmdlLnJlYWQgY29yZS5wdXJjaGFzZV9vcmRlcl9jaGFuZ2Uud3JpdGUgY29yZS5wdXJjaGFzZV9vcmRlcl9vbmx5LnJlYWQgY29yZS5wdXJjaGFzZV9vcmRlcl9vbmx5LndyaXRlIGNvcmUucHVyY2hhc2Vfb3JkZXIuYXNzaWdubWVudC5yZWFkIGNvcmUucHVyY2hhc2Vfb3JkZXIuYXNzaWdubWVudC53cml0ZSBjb3JlLnB1cmNoYXNlX29yZGVyLnJlYWQgY29yZS5wdXJjaGFzZV9vcmRlci53cml0ZSIsImF1ZCI6WyJjb3JlIl19.LaoxKDjsZqd36CfBFINVNrIctX1oRw71_bmDMwJdv4OVjqsZewm4tI4k18Y_g265KXWWbV2puS4UzDkLoTCkMbTL5AiudS65DBaJeKO2Nobo14LaLC65gy1qrPp-CuQdEqciv1TzdwgIQI1LQ2wLEaUobL93ND66gf1IwOfbEBjf_C9o7CzDiuZEwXMnly5uqpgHjpFadd5TT8CG44R_gUI52JOiJwf_uvIy24uwrEPGxZWeXpXvqB53ersAy5Z42y96z08LjejHYwEqdfwdk9JuKiP10r3brqMggcrGxk1cJ5Q-MroV24ZhI414VEh5bLKOxWiyVE5oxqAcKRZ9BA'  # Your Coupa API Access Token (Bearer token)
    TARGET_PURCHASE_ORDER_ID = '12345'  # The Coupa internal ID of the Purchase Order to update
    PDF_FILE_PATH = '/path/to/your/invoice.pdf'  # Absolute path to the PDF invoice file
    # The technical name of the custom field. This is crucial. 
    # Example: 'custom_fields[order_confirmation_proforma_invoice]'
    # You need to find the exact technical name in Coupa Setup > Company Setup > Custom Fields.
    CUSTOM_FIELD_NAME = 'custom_fields[order_confirmation_proforma_invoice]'
    # -------------------------------------------------------

    if 'yourcompany.coupahost.com' in COUPA_INSTANCE_URL or \
       'YOUR_ACCESS_TOKEN_HERE' in COUPA_ACCESS_TOKEN or \
       TARGET_PURCHASE_ORDER_ID == '12345' or \
       PDF_FILE_PATH == '/path/to/your/invoice.pdf':
        print("Please update COUPA_INSTANCE_URL, COUPA_ACCESS_TOKEN, TARGET_PURCHASE_ORDER_ID, and PDF_FILE_PATH with your actual Coupa details and file path.")
        print("Also, ensure CUSTOM_FIELD_NAME matches the technical name of your custom field in Coupa.")
    else:
        print(f"Attempting to upload {PDF_FILE_PATH} to PO {TARGET_PURCHASE_ORDER_ID} and update '{CUSTOM_FIELD_NAME}'...")
        success = upload_attachment_to_po(COUPA_INSTANCE_URL, COUPA_ACCESS_TOKEN, TARGET_PURCHASE_ORDER_ID, PDF_FILE_PATH, CUSTOM_FIELD_NAME)

        if success:
            print("Operation completed successfully.")
        else:
            print("Operation failed.")