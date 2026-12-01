
CREATE TABLE customers (
    customer_id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    email TEXT NOT NULL UNIQUE
);


CREATE TABLE products (
    product_id TEXT PRIMARY KEY,
    name TEXT NOT NULL,

    price_pkr INTEGER NOT NULL
        CHECK (price_pkr >= 0),

    stock_quantity INTEGER NOT NULL
        CHECK (stock_quantity >= 0)
);


CREATE TABLE orders (
    order_id TEXT PRIMARY KEY,

    customer_id TEXT NOT NULL
        REFERENCES customers(customer_id),

    order_date TEXT NOT NULL,

    status TEXT NOT NULL CHECK (
        status IN (
            'processing',
            'shipped',
            'delivered',
            'cancelled'
        )
    ),

    delivery_date TEXT,
    tracking_number TEXT UNIQUE
);


CREATE TABLE order_items (
    order_id TEXT NOT NULL
        REFERENCES orders(order_id),

    product_id TEXT NOT NULL
        REFERENCES products(product_id),

    quantity INTEGER NOT NULL
        CHECK (quantity > 0),

    unit_price_pkr INTEGER NOT NULL
        CHECK (unit_price_pkr >= 0),

    PRIMARY KEY (order_id, product_id)
);


CREATE TABLE policies (
    reason TEXT NOT NULL,

    action TEXT NOT NULL
        CHECK (
            action IN ('refund', 'replacement')
        ),

    return_window_days INTEGER NOT NULL
        CHECK (return_window_days >= 0),

    PRIMARY KEY (reason, action)
);


CREATE TABLE support_tickets (
    ticket_id TEXT PRIMARY KEY,

    order_id TEXT NOT NULL
        REFERENCES orders(order_id),

    issue TEXT NOT NULL,

    status TEXT NOT NULL DEFAULT 'open'
        CHECK (status IN ('open', 'resolved')),

    created_at TEXT NOT NULL
        DEFAULT CURRENT_TIMESTAMP
);


CREATE TABLE resolution_requests (
    request_id TEXT PRIMARY KEY,

    order_id TEXT NOT NULL,
    product_id TEXT NOT NULL,

    action TEXT NOT NULL
        CHECK (
            action IN ('refund', 'replacement')
        ),

    reason TEXT NOT NULL,

    status TEXT NOT NULL DEFAULT 'pending'
        CHECK (
            status IN (
                'pending',
                'approved',
                'rejected',
                'completed'
            )
        ),

    created_at TEXT NOT NULL
        DEFAULT CURRENT_TIMESTAMP,

    FOREIGN KEY (order_id, product_id)
        REFERENCES order_items(order_id, product_id),

    FOREIGN KEY (reason, action)
        REFERENCES policies(reason, action)
);
