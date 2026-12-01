# Payment and Delivery Modules — Setup Notes

This project adds two member-facing functions to the existing Django Library System.

## Payment Management (Member)
1. View Outstanding Fines
2. Choose Payment Method (Cash, Online Banking, E-wallet, Debit/Credit Card)
3. Submit Payment and receive a receipt after staff verification
4. View Payment History and cancel pending payments

Payments are recorded as **Pending Verification** first. This project does not connect to a real bank/payment gateway. A librarian verifies the payment from **Manage Payments**. Once verified as Paid, the system generates a receipt number and includes the amount in the loan's paid-fine total.

Members can cancel only pending payments. Paid payment records are retained.

## Delivery Management (Member)
1. Submit a delivery request for an active borrowed loan
2. Add, view, edit and delete saved delivery addresses
3. Track the delivery status and tracking number
4. Cancel a request while it is still Pending

Librarians update delivery statuses from **Manage Deliveries**. The tracking page displays the latest saved status; this implementation does not use GPS or a courier API for live map positioning.

## Setup
From the folder containing `manage.py`, run:

```bash
py manage.py migrate
py manage.py check
py manage.py runserver
```

If using `python` instead of the Windows Python launcher:

```bash
python manage.py migrate
python manage.py check
python manage.py runserver
```

The migration adds the two new staff permissions and assigns them to the existing Administrator and Librarian roles. Members see Payment and Delivery links when signed in. Librarians/Admins see **Manage Payments** and **Manage Deliveries**.

## Main URLs
- `/payments/` — member outstanding fines
- `/payments/history/` — member payment history
- `/payments/manage/` — staff payment management
- `/delivery/` — member delivery tracking
- `/delivery/request/` — request a book delivery
- `/delivery/addresses/` — member address book
- `/delivery/manage/` — staff delivery management
