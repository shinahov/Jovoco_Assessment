# Jovoco Assessment

This project is an assessment for **Jovoco**.

The source data is given as several **CSV files**.  
The task is to take this raw data, clean and normalize it, build a **star schema**, and then run analytical SQL queries on top of it.

## Current idea / plan

At the moment, I created the first data model as an ER / star schema diagram.

You can find the ER diagram below.

![Star Schema ER Diagram](docs/ER-diagram.png)

The idea is to model the analytical layer in this form:

- one central **fact table** over sales
- `dim_customer`
- `dim_store`
- `dim_product`

The fact table is based on sales lines / order items, because this gives enough detail for the required analytics.

## Data

The project is based on these CSV files:

- `orders.csv`
- `order_items.csv`
- `products.csv`
- `customers.csv`
- `stores.csv`

The data contains some small quality issues, for example:

- inconsistent date formats
- inconsistent naming / writing
- missing values in some places

Because of that, the data first has to be cleaned before it can be used for analytics.

## Next step

The next step is to load the data into a database.

In my case, for simplicity, I use **SQLite**.

After that, the plan is:

1. load raw CSV data into the database
2. clean and normalize the data
3. build the star schema
4. run the required analytics queries
