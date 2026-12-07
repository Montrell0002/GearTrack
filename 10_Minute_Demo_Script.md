# GearTrack — 10-Minute Demo Script

## 0:00–0:45 | Introduction
“Hello, my name is Montrell Spears. My project is GearTrack, a Campus Equipment Checkout and Inventory Management System. It is designed for a campus department or technology center that lends shared equipment to students.”

## 0:45–1:45 | Opportunity and product vision
“Departments need to know what equipment they own, what is available, who has an item, and when it is due. Paper logs and disconnected spreadsheets can make this difficult. GearTrack centralizes inventory records and checkout activity in one web application.”

## 1:45–2:30 | Persona and scenarios
“My persona is Alex, a campus technology desk assistant. Alex needs to add new assets, locate available equipment, record student checkouts, and process returns. These needs guided the user stories and features.”

## 2:30–3:15 | Architecture
“The frontend uses HTML templates and CSS. Flask handles routes and validation. SQLite stores equipment and checkout records. Docker packages the application and Gunicorn serves it. Render is the planned cloud platform, with a persistent disk configured for the database.”

## 3:15–7:15 | Live walkthrough
1. Open the deployed public URL.
2. Explain the total, available, checked-out, and overdue metrics.
3. Add a sample asset such as a laptop with asset tag DEMO-001.
4. Search for the item and use the availability filter.
5. Check it out using fictional borrower information and a due date.
6. Show that the item is now checked out.
7. Record the return and show that the item becomes available again.
8. Open checkout history and demonstrate CSV export.

Narration: “The workflow shows how inventory and checkout records stay connected. The application prevents a second active checkout for an item that is already on loan.”

## 7:15–8:15 | Testing
“The project includes pytest tests for dashboard loading, adding assets, duplicate asset-tag validation, checkout and return, CSRF protection, and CSV export. I run the tests with pytest and review the actual test results before submission.”

## 8:15–9:15 | Deployment
“The application is packaged with Docker and configured for Render. The SQLite database path points to a persistent disk so inventory data can survive service restarts. I verify the deployed application by repeating the core inventory and checkout workflow.”

## 9:15–10:00 | Lessons and conclusion
“This project helped me understand how user requirements translate into a database design and application workflow. I also learned how to validate data, preserve relationships between equipment and checkouts, test important scenarios, and prepare a containerized application for cloud deployment. Thank you.”
