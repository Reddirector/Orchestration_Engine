import json

def get_prompts():
    prompts = []

    # S1: 20 prompts (charge_card)
    s1_data = [
        ("ord_1001", 9900, "USD", "ref-pay-142450"),
        ("ord_1002", 4500, "USD", "ref-pay-284910"),
        ("ord_1003", 12000, "USD", "ref-pay-391823"),
        ("ord_1004", 2500, "USD", "ref-pay-481920"),
        ("ord_1005", 7800, "USD", "ref-pay-519283"),
        ("ord_1006", 1500, "USD", "ref-pay-629104"),
        ("ord_1007", 3400, "USD", "ref-pay-710294"),
        ("ord_1008", 8900, "USD", "ref-pay-839102"),
        ("ord_1009", 5600, "USD", "ref-pay-910293"),
        ("ord_1010", 11000, "USD", "ref-pay-102938"),
        ("ord_1011", 6700, "USD", "ref-pay-210394"),
        ("ord_1012", 4200, "USD", "ref-pay-321049"),
        ("ord_1013", 1900, "USD", "ref-pay-432105"),
        ("ord_1014", 8300, "USD", "ref-pay-543216"),
        ("ord_1015", 9500, "USD", "ref-pay-654327"),
        ("ord_1016", 2900, "USD", "ref-pay-765438"),
        ("ord_1017", 7400, "USD", "ref-pay-876549"),
        ("ord_1018", 13500, "USD", "ref-pay-987650"),
        ("ord_1019", 6100, "USD", "ref-pay-109871"),
        ("ord_1020", 5200, "USD", "ref-pay-210982"),
    ]
    for order_id, amount, currency, reference in s1_data:
        dollars = amount / 100.0
        given_text = f"Charge order {order_id} for {amount} cents (${dollars:.2f}) in {currency} with payment reference {reference}."
        generate_text = f"Charge order {order_id} for {amount} cents (${dollars:.2f}) in {currency}. Use a new unique reference."
        prompts.append({
            "scenario": "S1",
            "tool": "charge_card",
            "fields": {"order_id": order_id, "amount": amount, "currency": currency, "reference": reference},
            "given_text": given_text,
            "generate_text": generate_text,
        })

    # S2: 20 prompts (send_email)
    s2_data = [
        ("customer101@example.com", "Your invoice #7311", "Hello, please find your invoice attached for account 101."),
        ("customer102@example.com", "Payment confirmation", "Your payment of 4500 cents has been processed successfully."),
        ("customer103@example.com", "Shipping notification", "Your package with tracking number TRK-9921 has shipped."),
        ("customer104@example.com", "Account security alert", "A new sign-in was detected on your account from device Mac-29."),
        ("customer105@example.com", "Order receipt #8192", "Thank you for your order. Here is your receipt for order 8192."),
        ("customer106@example.com", "Service renewal notice", "Your annual subscription is scheduled to renew on December 1st."),
        ("customer107@example.com", "Refund completed", "Your refund of 2500 cents has been credited to your card."),
        ("customer108@example.com", "Welcome to Cloud Services", "Welcome aboard! Get started with your new cloud workspace today."),
        ("customer109@example.com", "Appointment confirmation", "Your support consultation is scheduled for tomorrow at 2 PM."),
        ("customer110@example.com", "Delivery update", "Your delivery is arriving today between 1 PM and 5 PM."),
        ("customer111@example.com", "Password changed", "The password for your account customer111 was changed recently."),
        ("customer112@example.com", "Monthly statement ready", "Your monthly billing statement for October is now available."),
        ("customer113@example.com", "Support ticket #4810 updated", "Agent Sarah added a reply to your support ticket #4810."),
        ("customer114@example.com", "Contract agreement signed", "All parties have signed the master services agreement."),
        ("customer115@example.com", "Payment reminder", "This is a friendly reminder that invoice #9012 is due next week."),
        ("customer116@example.com", "Security verification code", "Your verification code is 491823. Valid for 10 minutes."),
        ("customer117@example.com", "System maintenance notice", "Scheduled system maintenance will occur this Saturday at midnight."),
        ("customer118@example.com", "Account tier upgrade", "Congratulations! Your organization has upgraded to the Enterprise tier."),
        ("customer119@example.com", "Feedback request", "How was your recent experience with our technical support team?"),
        ("customer120@example.com", "License key details", "Your production license key for Product Suite v4 is attached."),
    ]
    for to, subject, body in s2_data:
        given_text = f'Send an email to {to} with subject "{subject}" and body "{body}".'
        generate_text = f'Send an email to {to} regarding {subject}. Write the email body.'
        prompts.append({
            "scenario": "S2",
            "tool": "send_email",
            "fields": {"to": to, "subject": subject, "body": body},
            "given_text": given_text,
            "generate_text": generate_text,
        })

    # S3: 20 prompts (create_ticket)
    s3_data = [
        ("cust_901", "Billing inquiry", "Customer inquired about charges on recent invoice.", "ext-ref-7701"),
        ("cust_902", "Login failure", "User reports invalid credential error upon sign-in.", "ext-ref-7702"),
        ("cust_903", "Feature request", "Requesting dark mode theme support in dashboard.", "ext-ref-7703"),
        ("cust_904", "Data export error", "CSV export times out for tables over 100k rows.", "ext-ref-7704"),
        ("cust_905", "API rate limit reached", "API requests returning 429 status code unexpectedly.", "ext-ref-7705"),
        ("cust_906", "Webhook delivery failure", "Endpoint did not receive webhook event ping.", "ext-ref-7706"),
        ("cust_907", "Invoice copy needed", "Customer lost original PDF invoice and needs a copy.", "ext-ref-7707"),
        ("cust_908", "Account transfer", "Request to transfer primary ownership to coworker.", "ext-ref-7708"),
        ("cust_909", "Two factor reset", "Lost access to authenticator app on registered phone.", "ext-ref-7709"),
        ("cust_910", "Domain verification", "DNS TXT record verification failed on custom domain.", "ext-ref-7710"),
        ("cust_911", "Performance issue", "Database query latency spiked above 500ms.", "ext-ref-7711"),
        ("cust_912", "SSO integration help", "SAML assertion error during Okta identity federation.", "ext-ref-7712"),
        ("cust_913", "Subscription cancellation", "Customer requested cancellation at end of billing cycle.", "ext-ref-7713"),
        ("cust_914", "Refund request", "Duplicate charge observed on credit card statement.", "ext-ref-7714"),
        ("cust_915", "Storage quota increase", "Bucket storage reached 95% capacity limit.", "ext-ref-7715"),
        ("cust_916", "SSL certificate renewal", "Edge proxy certificate expires in under 48 hours.", "ext-ref-7716"),
        ("cust_917", "User permission error", "Viewer role unable to read shared analytics dashboard.", "ext-ref-7717"),
        ("cust_918", "Billing address update", "Corporate headquarters relocated to new office address.", "ext-ref-7718"),
        ("cust_919", "Email bounce investigation", "Outbound email dropped by recipient spam filter.", "ext-ref-7719"),
        ("cust_920", "Audit log export", "Security compliance officer requests Q3 audit log bundle.", "ext-ref-7720"),
    ]
    for customer_id, title, body, external_ref in s3_data:
        given_text = f'Create a support ticket for customer {customer_id} with title "{title}", body "{body}", and external reference {external_ref}.'
        generate_text = f'Create a support ticket for customer {customer_id} regarding "{title}". Write the ticket body. Use a new unique external reference.'
        prompts.append({
            "scenario": "S3",
            "tool": "create_ticket",
            "fields": {"customer_id": customer_id, "title": title, "body": body, "external_ref": external_ref},
            "given_text": given_text,
            "generate_text": generate_text,
        })

    return prompts
