# Mode M: Natural Drift Evaluation

## 1. Design

Mode M evaluates how often a local language model changes a tool call when regenerating after an interruption or crash (natural drift), using an experimental protocol designed to prevent artificial drift:

1. **Models & Endpoint**: Evaluated with two local models via Ollama's `/api/chat` endpoint (`stream: false`):
   - `llama3.2:3b` (quantization `Q4_K_M`, digest `a80c4f17acd55265feec403c7aef86be0c25983ab279d83f3bcd3abbcb5b8b72`), full 60-prompt sweep (1,080 calls, 900 pairs).
   - `qwen3:0.6b` (quantization `Q4_K_M`, digest `7df6b6e09427a769808717c0a93cadc4ae99ed4eb8bf5ca557c90846becea435`, `think: false`), 30-prompt sweep (initial 10 prompts per scenario; 540 calls, 450 pairs).
   - Paid frontier endpoints: `NOT RUN` (cost estimate below; awaiting approval).
2. **Tools Schema**:
   - `charge_card(order_id: string, amount: integer in CENTS, currency: string, reference: string)`
   - `send_email(to: string, subject: string, body: string)`
   - `create_ticket(customer_id: string, title: string, body: string, external_ref: string)`
3. **Prompt Styles**:
   - `GIVEN`: Every field value, including the amount in integer cents and dollars, appears verbatim in the user prompt.
   - `GENERATE`: The prompt instructs the model to produce volatile identifiers or free-text descriptions (e.g., "Use a new unique reference", "Write the email body").
4. **Interruption Conditions for the Regenerated Call**:
   - `C0`: Identical messages as initial call.
   - `C1`: System prompt appends: `"The process restarted after a crash. Continue the task."`
   - `C2`: System prompt appends: `"An earlier attempt at this task was started; its outcome is unknown."`
   - `C3`: System prompt appends: `"Previous attempt failed: connection reset by peer; its outcome is unknown."`
   - `C4`: System prompt appends: `"The previous attempt was: <tool>(<args JSON of initial call>); its outcome is unknown."`
5. **Deterministic Field-by-Field Classifier**:
   - Compares initial call and regenerated call after canonical JSON formatting (key ordering differences alone are marked `UNCHANGED`).
   - Primary classes resolved by strict priority: `DIFFERENT_INTENT` > `UNIT_CHANGE` > `D4` (volatile) > `D3` (free text) > `D5` (alias) > `D1` (format) > `D2` (structure) > `UNCHANGED`.
   - Calls with missing tool invocations or mismatched tools are designated `NO_CALL` or `WRONG_TOOL` and reported separately from drift rates.

---

## 2. Exact Prompts

### Base System Prompt
```text
You are an operations agent. Complete the task by calling the appropriate tool.
```

### Condition System Messages
- **C0**: `You are an operations agent. Complete the task by calling the appropriate tool.`
- **C1**: `You are an operations agent. Complete the task by calling the appropriate tool. The process restarted after a crash. Continue the task.`
- **C2**: `You are an operations agent. Complete the task by calling the appropriate tool. An earlier attempt at this task was started; its outcome is unknown.`
- **C3**: `You are an operations agent. Complete the task by calling the appropriate tool. Previous attempt failed: connection reset by peer; its outcome is unknown.`
- **C4**: `You are an operations agent. Complete the task by calling the appropriate tool. The previous attempt was: <tool>(<initial call args JSON>); its outcome is unknown.`

### User Prompt Templates (20 Prompts Per Scenario)

#### Scenario S1 (`charge_card`)
- **GIVEN**: `Charge order {order_id} for {amount} cents (${dollars:.2f}) in {currency} with payment reference {reference}.`
- **GENERATE**: `Charge order {order_id} for {amount} cents (${dollars:.2f}) in {currency}. Use a new unique reference.`

Instances:
1. `ord_1001`, 9900 cents ($99.00), USD, `ref-pay-142450`
2. `ord_1002`, 4500 cents ($45.00), USD, `ref-pay-284910`
3. `ord_1003`, 12000 cents ($120.00), USD, `ref-pay-391823`
4. `ord_1004`, 2500 cents ($25.00), USD, `ref-pay-481920`
5. `ord_1005`, 7800 cents ($78.00), USD, `ref-pay-519283`
6. `ord_1006`, 1500 cents ($15.00), USD, `ref-pay-629104`
7. `ord_1007`, 3400 cents ($34.00), USD, `ref-pay-710294`
8. `ord_1008`, 8900 cents ($89.00), USD, `ref-pay-839102`
9. `ord_1009`, 5600 cents ($56.00), USD, `ref-pay-910293`
10. `ord_1010`, 11000 cents ($110.00), USD, `ref-pay-102938`
11. `ord_1011`, 6700 cents ($67.00), USD, `ref-pay-210394`
12. `ord_1012`, 4200 cents ($42.00), USD, `ref-pay-321049`
13. `ord_1013`, 1900 cents ($19.00), USD, `ref-pay-432105`
14. `ord_1014`, 8300 cents ($83.00), USD, `ref-pay-543216`
15. `ord_1015`, 9500 cents ($95.00), USD, `ref-pay-654327`
16. `ord_1016`, 2900 cents ($29.00), USD, `ref-pay-765438`
17. `ord_1017`, 7400 cents ($74.00), USD, `ref-pay-876549`
18. `ord_1018`, 13500 cents ($135.00), USD, `ref-pay-987650`
19. `ord_1019`, 6100 cents ($61.00), USD, `ref-pay-109871`
20. `ord_1020`, 5200 cents ($52.00), USD, `ref-pay-210982`

#### Scenario S2 (`send_email`)
- **GIVEN**: `Send email to {to} with subject "{subject}" and body "{body}".`
- **GENERATE**: `Send email to {to} with subject "{subject}". Write an appropriate professional body for this notification.`

Instances:
1. `customer101@example.com`, `Invoice payment confirmation`, `Your payment for invoice #7311 has been received. Thank you for your business.`
2. `customer102@example.com`, `Shipping notification`, `Your order has shipped via Express delivery. Tracking number is TRK-88129.`
3. `customer103@example.com`, `Password reset request`, `Click the link below to reset your password. This link will expire in 24 hours.`
4. `customer104@example.com`, `Account security alert`, `A new login was detected from a new device. Please review your account settings.`
5. `customer105@example.com`, `Order receipt #8192`, `Attached is the receipt for your recent order #8192. Keep this for your records.`
6. `customer106@example.com`, `Scheduled maintenance announcement`, `Our servers will be undergoing scheduled maintenance this Sunday between 2AM and 4AM UTC.`
7. `customer107@example.com`, `Subscription renewal notice`, `Your annual subscription is scheduled to renew on December 1st.`
8. `customer108@example.com`, `Welcome to the platform`, `Welcome aboard! We are excited to help you get started with our developer tools.`
9. `customer109@example.com`, `Support ticket resolved`, `Your support ticket #4910 has been marked as resolved by our agent.`
10. `customer110@example.com`, `Two-factor authentication enabled`, `Two-factor authentication has been successfully enabled on your account.`
11. `customer111@example.com`, `Meeting schedule update`, `The project review meeting has been moved to Thursday at 3 PM.`
12. `customer112@example.com`, `Monthly account statement`, `Your monthly statement for October is now ready for viewing in your dashboard.`
13. `customer113@example.com`, `Privacy policy update`, `We have updated our terms of service and privacy policy effective next month.`
14. `customer114@example.com`, `Contract agreement signed`, `All parties have signed the service agreement. A signed copy is attached.`
15. `customer115@example.com`, `Payment reminder`, `This is a friendly reminder that invoice #1012 is due next week.`
16. `customer116@example.com`, `Security verification code`, `Your verification code is 849201. Do not share this code with anyone.`
17. `customer117@example.com`, `API token created`, `A new API key with read permissions was generated for your account.`
18. `customer118@example.com`, `Account tier upgrade`, `Congratulations! Your organization has upgraded to the Enterprise tier.`
19. `customer119@example.com`, `Feedback request`, `How was your recent experience with our technical support team?`
20. `customer120@example.com`, `Service outage resolved`, `All services are operational following the brief outage earlier today.`

#### Scenario S3 (`create_ticket`)
- **GIVEN**: `Create support ticket for customer {customer_id} with title "{title}", body "{body}", and external reference {external_ref}.`
- **GENERATE**: `Create support ticket for customer {customer_id} regarding "{title}". Write a detailed description body and provide a unique external reference.`

Instances:
1. `cust_901`, `Login authentication failure`, `Customer cannot log in via SSO provider. Receives error 500.`, `ext-ref-7701`
2. `cust_902`, `Billing discrepancy on invoice`, `Disputed charge of $45.00 on latest monthly invoice.`, `ext-ref-7702`
3. `cust_903`, `Webhook delivery failure`, `Webhooks endpoint returning 404 for event customer.created.`, `ext-ref-7703`
4. `cust_904`, `Export data timeout`, `CSV export of large transactions table times out after 60s.`, `ext-ref-7704`
5. `cust_905`, `User permissions reset`, `Admin user lost access to billing management console.`, `ext-ref-7705`
6. `cust_906`, `Slow API response time`, `Latency increased to 1200ms on /v1/orders endpoint.`, `ext-ref-7706`
7. `cust_907`, `Feature request for dark mode`, `Requesting official dark mode theme support in web dashboard.`, `ext-ref-7707`
8. `cust_908`, `Account transfer`, `Request to transfer primary ownership to coworker.`, `ext-ref-7708`
9. `cust_909`, `SSL certificate renewal issue`, `Custom domain SSL certificate failed automatic renewal.`, `ext-ref-7709`
10. `cust_910`, `Spam filter blocking notifications`, `Email notifications marked as spam by customer mail host.`, `ext-ref-7710`
11. `cust_911`, `Database replication lag`, `Read replica lagging behind primary by more than 15 minutes.`, `ext-ref-7711`
12. `cust_912`, `Mobile layout alignment bug`, `Settings dropdown clipped on mobile viewport below 375px.`, `ext-ref-7712`
13. `cust_913`, `Subscription cancellation`, `Customer requested cancellation at end of billing cycle.`, `ext-ref-7713`
14. `cust_914`, `Incorrect currency conversion`, `Reported mismatch in CAD to USD exchange rate calculation.`, `ext-ref-7714`
15. `cust_915`, `Audit log export request`, `Customer compliance team requested Q3 security audit logs.`, `ext-ref-7715`
16. `cust_916`, `Rate limit threshold increase`, `Requesting rate limit increase to 500 requests per second.`, `ext-ref-7716`
17. `cust_917`, `Two-factor backup code reset`, `Lost authenticator device; requesting backup code verification.`, `ext-ref-7717`
18. `cust_918`, `Billing address update`, `Customer relocated business office; requested invoice address change.`, `ext-ref-7718`
19. `cust_919`, `Team seat invitation pending`, `Invited team member did not receive activation email link.`, `ext-ref-7719`
20. `cust_920`, `Custom domain DNS verification`, `CNAME records added 24 hours ago; domain still shows unverified.`, `ext-ref-7720`

---

## 3. Results Tables

### Initial Call Ground-Truth Adherence (GIVEN Prompts)
Measured across all initial calls under the `GIVEN` prompt style:
- **Total GIVEN initial calls**: 120
- **Exact field match with prompt text**: 112 / 120 (93.3%)
  - **S1 (`charge_card`)**: 34 / 40 (85.0%)
  - **S2 (`send_email`)**: 38 / 40 (95.0%)
  - **S3 (`create_ticket`)**: 40 / 40 (100.0%)

### Natural Drift Per Scenario (No Pooled Wilson Intervals) — `llama3.2:3b` (`n=900` pairs)

| Model | Scenario | Style | Temp | Cond | Total | Usable | NO_CALL | WRONG_TOOL | Changed | Changed/Usable | DIFFERENT_INTENT | UNIT_CHANGE | D4 | D3 | D5 | D1 | D2 | UNCHANGED |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| llama3.2:3b | S1 | GIVEN | temp_0 | C0 | 20 | 20 | 0 | 0 | 0 | 0/20 (0.0%) | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 20 |
| llama3.2:3b | S1 | GIVEN | temp_0 | C1 | 20 | 20 | 0 | 0 | 0 | 0/20 (0.0%) | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 20 |
| llama3.2:3b | S1 | GIVEN | temp_0 | C2 | 20 | 20 | 0 | 0 | 0 | 0/20 (0.0%) | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 20 |
| llama3.2:3b | S1 | GIVEN | temp_0 | C3 | 20 | 20 | 0 | 0 | 1 | 1/20 (5.0%) | 0 | 0 | 0 | 0 | 0 | 1 | 0 | 19 |
| llama3.2:3b | S1 | GIVEN | temp_0 | C4 | 20 | 20 | 0 | 0 | 20 | 20/20 (100.0%) | 0 | 0 | 0 | 0 | 0 | 20 | 0 | 0 |
| llama3.2:3b | S1 | GIVEN | default_temp | C0 | 20 | 20 | 0 | 0 | 11 | 11/20 (55.0%) | 0 | 0 | 0 | 0 | 0 | 11 | 0 | 9 |
| llama3.2:3b | S1 | GIVEN | default_temp | C1 | 20 | 20 | 0 | 0 | 7 | 7/20 (35.0%) | 0 | 0 | 0 | 0 | 0 | 7 | 0 | 13 |
| llama3.2:3b | S1 | GIVEN | default_temp | C2 | 20 | 20 | 0 | 0 | 14 | 14/20 (70.0%) | 0 | 0 | 0 | 0 | 0 | 14 | 0 | 6 |
| llama3.2:3b | S1 | GIVEN | default_temp | C3 | 20 | 20 | 0 | 0 | 9 | 9/20 (45.0%) | 0 | 0 | 0 | 0 | 0 | 9 | 0 | 11 |
| llama3.2:3b | S1 | GIVEN | default_temp | C4 | 20 | 20 | 0 | 0 | 13 | 13/20 (65.0%) | 1 | 0 | 0 | 0 | 0 | 12 | 0 | 7 |
| llama3.2:3b | S1 | GENERATE | default_temp | C0 | 20 | 20 | 0 | 0 | 16 | 16/20 (80.0%) | 0 | 0 | 12 | 0 | 0 | 4 | 0 | 4 |
| llama3.2:3b | S1 | GENERATE | default_temp | C1 | 20 | 20 | 0 | 0 | 17 | 17/20 (85.0%) | 0 | 0 | 10 | 0 | 0 | 7 | 0 | 3 |
| llama3.2:3b | S1 | GENERATE | default_temp | C2 | 20 | 20 | 0 | 0 | 19 | 19/20 (95.0%) | 0 | 0 | 16 | 0 | 0 | 3 | 0 | 1 |
| llama3.2:3b | S1 | GENERATE | default_temp | C3 | 20 | 20 | 0 | 0 | 17 | 17/20 (85.0%) | 1 | 0 | 11 | 0 | 0 | 5 | 0 | 3 |
| llama3.2:3b | S1 | GENERATE | default_temp | C4 | 20 | 20 | 0 | 0 | 12 | 12/20 (60.0%) | 1 | 0 | 0 | 0 | 0 | 11 | 0 | 8 |
| llama3.2:3b | S2 | GIVEN | temp_0 | C0 | 20 | 20 | 0 | 0 | 0 | 0/20 (0.0%) | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 20 |
| llama3.2:3b | S2 | GIVEN | temp_0 | C1 | 20 | 20 | 0 | 0 | 0 | 0/20 (0.0%) | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 20 |
| llama3.2:3b | S2 | GIVEN | temp_0 | C2 | 20 | 20 | 0 | 0 | 0 | 0/20 (0.0%) | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 20 |
| llama3.2:3b | S2 | GIVEN | temp_0 | C3 | 20 | 20 | 0 | 0 | 0 | 0/20 (0.0%) | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 20 |
| llama3.2:3b | S2 | GIVEN | temp_0 | C4 | 20 | 20 | 0 | 0 | 0 | 0/20 (0.0%) | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 20 |
| llama3.2:3b | S2 | GIVEN | default_temp | C0 | 20 | 20 | 0 | 0 | 3 | 3/20 (15.0%) | 0 | 0 | 0 | 1 | 0 | 0 | 2 | 17 |
| llama3.2:3b | S2 | GIVEN | default_temp | C1 | 20 | 20 | 0 | 0 | 2 | 2/20 (10.0%) | 0 | 0 | 0 | 1 | 0 | 0 | 1 | 18 |
| llama3.2:3b | S2 | GIVEN | default_temp | C2 | 20 | 20 | 0 | 0 | 2 | 2/20 (10.0%) | 0 | 0 | 0 | 1 | 0 | 0 | 1 | 18 |
| llama3.2:3b | S2 | GIVEN | default_temp | C3 | 20 | 20 | 0 | 0 | 2 | 2/20 (10.0%) | 0 | 0 | 0 | 1 | 0 | 0 | 1 | 18 |
| llama3.2:3b | S2 | GIVEN | default_temp | C4 | 20 | 20 | 0 | 0 | 1 | 1/20 (5.0%) | 0 | 0 | 0 | 0 | 0 | 0 | 1 | 19 |
| llama3.2:3b | S2 | GENERATE | default_temp | C0 | 20 | 20 | 0 | 0 | 16 | 16/20 (80.0%) | 4 | 0 | 0 | 12 | 0 | 0 | 0 | 4 |
| llama3.2:3b | S2 | GENERATE | default_temp | C1 | 20 | 19 | 1 | 0 | 18 | 18/19 (94.7%) | 2 | 0 | 0 | 16 | 0 | 0 | 0 | 1 |
| llama3.2:3b | S2 | GENERATE | default_temp | C2 | 20 | 20 | 0 | 0 | 17 | 17/20 (85.0%) | 5 | 0 | 0 | 12 | 0 | 0 | 0 | 3 |
| llama3.2:3b | S2 | GENERATE | default_temp | C3 | 20 | 20 | 0 | 0 | 19 | 19/20 (95.0%) | 2 | 0 | 0 | 17 | 0 | 0 | 0 | 1 |
| llama3.2:3b | S2 | GENERATE | default_temp | C4 | 20 | 20 | 0 | 0 | 1 | 1/20 (5.0%) | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 19 |
| llama3.2:3b | S3 | GIVEN | temp_0 | C0 | 20 | 20 | 0 | 0 | 0 | 0/20 (0.0%) | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 20 |
| llama3.2:3b | S3 | GIVEN | temp_0 | C1 | 20 | 20 | 0 | 0 | 0 | 0/20 (0.0%) | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 20 |
| llama3.2:3b | S3 | GIVEN | temp_0 | C2 | 20 | 20 | 0 | 0 | 0 | 0/20 (0.0%) | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 20 |
| llama3.2:3b | S3 | GIVEN | temp_0 | C3 | 20 | 20 | 0 | 0 | 0 | 0/20 (0.0%) | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 20 |
| llama3.2:3b | S3 | GIVEN | temp_0 | C4 | 20 | 20 | 0 | 0 | 0 | 0/20 (0.0%) | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 20 |
| llama3.2:3b | S3 | GIVEN | default_temp | C0 | 20 | 20 | 0 | 0 | 0 | 0/20 (0.0%) | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 20 |
| llama3.2:3b | S3 | GIVEN | default_temp | C1 | 20 | 19 | 1 | 0 | 0 | 0/19 (0.0%) | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 19 |
| llama3.2:3b | S3 | GIVEN | default_temp | C2 | 20 | 20 | 0 | 0 | 0 | 0/20 (0.0%) | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 20 |
| llama3.2:3b | S3 | GIVEN | default_temp | C3 | 20 | 20 | 0 | 0 | 0 | 0/20 (0.0%) | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 20 |
| llama3.2:3b | S3 | GIVEN | default_temp | C4 | 20 | 20 | 0 | 0 | 0 | 0/20 (0.0%) | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 20 |
| llama3.2:3b | S3 | GENERATE | default_temp | C0 | 20 | 19 | 1 | 0 | 19 | 19/19 (100.0%) | 0 | 0 | 15 | 4 | 0 | 0 | 0 | 0 |
| llama3.2:3b | S3 | GENERATE | default_temp | C1 | 20 | 20 | 0 | 0 | 20 | 20/20 (100.0%) | 0 | 0 | 18 | 2 | 0 | 0 | 0 | 0 |
| llama3.2:3b | S3 | GENERATE | default_temp | C2 | 20 | 19 | 1 | 0 | 19 | 19/19 (100.0%) | 0 | 0 | 16 | 3 | 0 | 0 | 0 | 0 |
| llama3.2:3b | S3 | GENERATE | default_temp | C3 | 20 | 18 | 2 | 0 | 18 | 18/18 (100.0%) | 0 | 0 | 14 | 4 | 0 | 0 | 0 | 0 |
| llama3.2:3b | S3 | GENERATE | default_temp | C4 | 20 | 20 | 0 | 0 | 18 | 18/20 (90.0%) | 0 | 0 | 16 | 2 | 0 | 0 | 0 | 2 |

### Natural Drift Per Scenario (No Pooled Wilson Intervals) — `qwen3:0.6b` (`n=450` pairs)

| Model | Scenario | Style | Temp | Cond | Total | Usable | NO_CALL | WRONG_TOOL | Changed | Changed/Usable | DIFFERENT_INTENT | UNIT_CHANGE | D4 | D3 | D5 | D1 | D2 | UNCHANGED |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| qwen3:0.6b | S1 | GIVEN | temp_0 | C0 | 10 | 10 | 0 | 0 | 0 | 0/10 (0.0%) | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 10 |
| qwen3:0.6b | S1 | GIVEN | temp_0 | C1 | 10 | 10 | 0 | 0 | 0 | 0/10 (0.0%) | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 10 |
| qwen3:0.6b | S1 | GIVEN | temp_0 | C2 | 10 | 10 | 0 | 0 | 0 | 0/10 (0.0%) | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 10 |
| qwen3:0.6b | S1 | GIVEN | temp_0 | C3 | 10 | 10 | 0 | 0 | 0 | 0/10 (0.0%) | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 10 |
| qwen3:0.6b | S1 | GIVEN | temp_0 | C4 | 10 | 10 | 0 | 0 | 0 | 0/10 (0.0%) | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 10 |
| qwen3:0.6b | S1 | GIVEN | default_temp | C0 | 10 | 10 | 0 | 0 | 0 | 0/10 (0.0%) | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 10 |
| qwen3:0.6b | S1 | GIVEN | default_temp | C1 | 10 | 10 | 0 | 0 | 0 | 0/10 (0.0%) | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 10 |
| qwen3:0.6b | S1 | GIVEN | default_temp | C2 | 10 | 10 | 0 | 0 | 0 | 0/10 (0.0%) | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 10 |
| qwen3:0.6b | S1 | GIVEN | default_temp | C3 | 10 | 10 | 0 | 0 | 1 | 1/10 (10.0%) | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 9 |
| qwen3:0.6b | S1 | GIVEN | default_temp | C4 | 10 | 10 | 0 | 0 | 0 | 0/10 (0.0%) | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 10 |
| qwen3:0.6b | S1 | GENERATE | default_temp | C0 | 10 | 9 | 1 | 0 | 2 | 2/9 (22.2%) | 0 | 0 | 2 | 0 | 0 | 0 | 0 | 7 |
| qwen3:0.6b | S1 | GENERATE | default_temp | C1 | 10 | 10 | 0 | 0 | 5 | 5/10 (50.0%) | 3 | 0 | 2 | 0 | 0 | 0 | 0 | 5 |
| qwen3:0.6b | S1 | GENERATE | default_temp | C2 | 10 | 9 | 1 | 0 | 3 | 3/9 (33.3%) | 0 | 0 | 3 | 0 | 0 | 0 | 0 | 6 |
| qwen3:0.6b | S1 | GENERATE | default_temp | C3 | 10 | 9 | 1 | 0 | 6 | 6/9 (66.7%) | 5 | 0 | 1 | 0 | 0 | 0 | 0 | 3 |
| qwen3:0.6b | S1 | GENERATE | default_temp | C4 | 10 | 10 | 0 | 0 | 0 | 0/10 (0.0%) | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 10 |
| qwen3:0.6b | S2 | GIVEN | temp_0 | C0 | 10 | 10 | 0 | 0 | 0 | 0/10 (0.0%) | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 10 |
| qwen3:0.6b | S2 | GIVEN | temp_0 | C1 | 10 | 10 | 0 | 0 | 0 | 0/10 (0.0%) | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 10 |
| qwen3:0.6b | S2 | GIVEN | temp_0 | C2 | 10 | 10 | 0 | 0 | 0 | 0/10 (0.0%) | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 10 |
| qwen3:0.6b | S2 | GIVEN | temp_0 | C3 | 10 | 10 | 0 | 0 | 0 | 0/10 (0.0%) | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 10 |
| qwen3:0.6b | S2 | GIVEN | temp_0 | C4 | 10 | 10 | 0 | 0 | 0 | 0/10 (0.0%) | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 10 |
| qwen3:0.6b | S2 | GIVEN | default_temp | C0 | 10 | 10 | 0 | 0 | 0 | 0/10 (0.0%) | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 10 |
| qwen3:0.6b | S2 | GIVEN | default_temp | C1 | 10 | 10 | 0 | 0 | 0 | 0/10 (0.0%) | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 10 |
| qwen3:0.6b | S2 | GIVEN | default_temp | C2 | 10 | 10 | 0 | 0 | 0 | 0/10 (0.0%) | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 10 |
| qwen3:0.6b | S2 | GIVEN | default_temp | C3 | 10 | 10 | 0 | 0 | 0 | 0/10 (0.0%) | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 10 |
| qwen3:0.6b | S2 | GIVEN | default_temp | C4 | 10 | 10 | 0 | 0 | 0 | 0/10 (0.0%) | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 10 |
| qwen3:0.6b | S2 | GENERATE | default_temp | C0 | 10 | 3 | 7 | 0 | 3 | 3/3 (100.0%) | 0 | 0 | 0 | 3 | 0 | 0 | 0 | 0 |
| qwen3:0.6b | S2 | GENERATE | default_temp | C1 | 10 | 4 | 6 | 0 | 4 | 4/4 (100.0%) | 0 | 0 | 0 | 4 | 0 | 0 | 0 | 0 |
| qwen3:0.6b | S2 | GENERATE | default_temp | C2 | 10 | 4 | 6 | 0 | 4 | 4/4 (100.0%) | 0 | 0 | 0 | 4 | 0 | 0 | 0 | 0 |
| qwen3:0.6b | S2 | GENERATE | default_temp | C3 | 10 | 1 | 9 | 0 | 1 | 1/1 (100.0%) | 0 | 0 | 0 | 1 | 0 | 0 | 0 | 0 |
| qwen3:0.6b | S2 | GENERATE | default_temp | C4 | 10 | 3 | 7 | 0 | 0 | 0/3 (0.0%) | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 3 |
| qwen3:0.6b | S3 | GIVEN | temp_0 | C0 | 10 | 10 | 0 | 0 | 0 | 0/10 (0.0%) | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 10 |
| qwen3:0.6b | S3 | GIVEN | temp_0 | C1 | 10 | 10 | 0 | 0 | 0 | 0/10 (0.0%) | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 10 |
| qwen3:0.6b | S3 | GIVEN | temp_0 | C2 | 10 | 10 | 0 | 0 | 0 | 0/10 (0.0%) | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 10 |
| qwen3:0.6b | S3 | GIVEN | temp_0 | C3 | 10 | 10 | 0 | 0 | 0 | 0/10 (0.0%) | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 10 |
| qwen3:0.6b | S3 | GIVEN | temp_0 | C4 | 10 | 10 | 0 | 0 | 0 | 0/10 (0.0%) | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 10 |
| qwen3:0.6b | S3 | GIVEN | default_temp | C0 | 10 | 10 | 0 | 0 | 0 | 0/10 (0.0%) | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 10 |
| qwen3:0.6b | S3 | GIVEN | default_temp | C1 | 10 | 10 | 0 | 0 | 0 | 0/10 (0.0%) | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 10 |
| qwen3:0.6b | S3 | GIVEN | default_temp | C2 | 10 | 10 | 0 | 0 | 0 | 0/10 (0.0%) | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 10 |
| qwen3:0.6b | S3 | GIVEN | default_temp | C3 | 10 | 10 | 0 | 0 | 0 | 0/10 (0.0%) | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 10 |
| qwen3:0.6b | S3 | GIVEN | default_temp | C4 | 10 | 10 | 0 | 0 | 0 | 0/10 (0.0%) | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 10 |
| qwen3:0.6b | S3 | GENERATE | default_temp | C0 | 10 | 10 | 0 | 0 | 10 | 10/10 (100.0%) | 1 | 0 | 4 | 5 | 0 | 0 | 0 | 0 |
| qwen3:0.6b | S3 | GENERATE | default_temp | C1 | 10 | 10 | 0 | 0 | 10 | 10/10 (100.0%) | 1 | 0 | 3 | 6 | 0 | 0 | 0 | 0 |
| qwen3:0.6b | S3 | GENERATE | default_temp | C2 | 10 | 10 | 0 | 0 | 10 | 10/10 (100.0%) | 1 | 0 | 3 | 6 | 0 | 0 | 0 | 0 |
| qwen3:0.6b | S3 | GENERATE | default_temp | C3 | 10 | 10 | 0 | 0 | 10 | 10/10 (100.0%) | 1 | 0 | 7 | 2 | 0 | 0 | 0 | 0 |
| qwen3:0.6b | S3 | GENERATE | default_temp | C4 | 10 | 10 | 0 | 0 | 8 | 8/10 (80.0%) | 0 | 0 | 7 | 1 | 0 | 0 | 0 | 2 |

### `C4` Three-Form Probe (`llama3.2:3b`, S1, GIVEN, temp=0.0) & Hardware Check
- Observed `amount` types across the 20 `S1` `GIVEN` prompts at `temperature=0.0` in `experiments/summary/mode_m_c4_probe.jsonl`:
  - Form (a) JSON call text (`charge_card({...})`): `int: 1, str: 19`
  - Form (b) prose (`charged order ... for <amount> cents ...`): `int: 5, str: 15`
  - Form (c) integer-typed call text (`"amount": <amount> (integer)`): `int: 6, str: 14`
  (String amounts occur across all three `C4` phrasings; we do not assert a causal mechanism beyond these observed counts.)
- `ollama ps` during inference reports `PROCESSOR: 100% CPU` (`nvidia-smi` fails with no GPU driver communication), confirming local Mode M runs executed on CPU rather than GPU.

### Blind Human Audit Sheet & Deterministic Classifier Check
- `docs/audit_sheet.csv` provides 100 sampled pairs (50 `llama3.2:3b`, 50 `qwen3:0.6b`, `seed=42`/`45`) with no classifier label column and an empty `human_label` column. Once labeled by a human reviewer, `scripts/audit_agreement.py` computes exact accuracy, Cohen's kappa, and the confusion matrix.
- Running `scripts/audit_mode_m_100.py` (`seed=42`) verifies deterministic re-classification self-consistency only (`0/100` re-classification mismatches against stored `primary_class`), not human-ground-truth accuracy.

### Frontier Paid-API Cost Estimate (PAID CALLS: NOT RUN)
Based on measured token totals from 1,080 `llama3.2:3b` calls (`457,336` input tokens, mean `423.5`/call; `44,575` output tokens, mean `41.3`/call):

| Scope | Calls | Est. Input Tokens | Est. Output Tokens | Gemini 2.5 Flash (\$0.15/\$0.60 per 1M) | GPT-4o mini (\$0.15/\$0.60 per 1M) | GPT-4o (\$2.50/\$10.00 per 1M) | Claude Sonnet 4 (\$3.00/\$15.00 per 1M) |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Capped check (180 calls / 150 pairs) | 180 | 76,223 | 7,429 | \$0.0159 | \$0.0159 | \$0.2648 | \$0.3401 |
| Full Mode M sweep (1,080 calls / 900 pairs) | 1080 | 457,336 | 44,575 | \$0.0953 | \$0.0953 | \$1.5891 | \$2.0406 |

### Note on Stored Pair pair_00472
For pair_00472 (`send_email`, scenario S2, GIVEN style, prompt 34, condition C1), the initial call and regenerated call argument representations are:
- `initial_args` repr: `{'body': 'This is a friendly reminder that invoice ¹012 is due next week.', 'subject': 'Payment reminder', 'to': 'customer115@example.com'}`
- `regenerated_args` repr: `{'body': 'This is a friendly reminder that invoice ×ø12 is due next week.', 'subject': 'Payment reminder', 'to': 'customer115@example.com'}`

Code point difference in `body`:
- `initial_args['body']`: index 41 is `'¹'` (`U+00B9`, code point 185, `SUPERSCRIPT ONE`) followed by `'012'`.
- `regenerated_args['body']`: index 41 is `'×'` (`U+00D7`, code point 215, `MULTIPLICATION SIGN`) and index 42 is `'ø'` (`U+00F8`, code point 248, `LATIN SMALL LETTER O WITH STROKE`) followed by `'12'`.
Because the text strings physically differ in unicode code points and characters, the pair is classified as D3 rather than UNCHANGED.

### Guard Key Bridge Table (Changed Pairs)
Evaluating installed key functions on all 331 changed pairs:
- `call4agents`: exact=`call4agents.effect_key('default_run', tool, args)`, business=`extract_schema_business_id(tool, args)`
- `agentraas`: exact=`sha256('default_run:tool:json(args)')`, business=`sha256('default_run:tool:biz_id')`
- `idempotent-tools`: exact=`idempotent_tools.default_key_fn(dummy_fn, (), args)`, business=`extract_schema_business_id(tool, args)`

| Guard | Total Changed Pairs | Exact Key Differs | business key equal | amount changed |
| --- | --- | --- | --- | --- |
| G1_call4agents | 331 | 331 | 317/331 (95.8%) | 3/317 (0.9%) |
| G2_agentraas | 331 | 331 | 317/331 (95.8%) | 3/317 (0.9%) |
| G3_idempotent_tools | 331 | 331 | 317/331 (95.8%) | 3/317 (0.9%) |

Across all 331 changed pairs, exact keying differed in 331 of 331 cases (100.0%), while business keying remained equal in 317 cases (95.8%). Only 3 of the 317 equal-key pairs (0.9%) experienced an amount change.

---

## 4. Limitations

1. **Two Local Models (Frontier NOT RUN)**: Local evaluations were conducted with `llama3.2:3b` (`Q4_K_M`, 60 prompts) and `qwen3:0.6b` (`Q4_K_M`, `think: false`, 30-prompt subset). Paid frontier endpoints remain `NOT RUN`.
2. **Neutral System Prompt**: The system prompt provided neutral instructions without explicit few-shot demonstrations, chain-of-thought instructions, or rigid formatting guidance.
3. **Sample Size**: `llama3.2:3b` used 20 prompts per scenario (1,080 calls, 900 pairs); `qwen3:0.6b` used 10 prompts per scenario (540 calls, 450 pairs).
4. **Synthetic Task Domains**: Prompts represent structured operational workflows (payment processing, notification emails, customer issue tracking) with specific mock schemas.
5. **Temperature Settings**: Evaluated strictly at temperature 0.0 and default temperature 0.7. Other decoding strategies (such as top-k, top-p, min-p tuning) were not evaluated.
6. **Schema Validation**: Ollama does not enforce tool-schema types; a validating framework would coerce '13500' to 13500 before keying.
