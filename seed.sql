
INSERT INTO customers VALUES
    ('C-001', 'Ali Demo', 'ali@example.com'),
    ('C-002', 'Sara Demo', 'sara@example.com'),
    ('C-003', 'Ahmed Demo', 'ahmed@example.com');


INSERT INTO products VALUES
    ('P-101', 'Dell Laptop', 150000, 8),
    ('P-102', 'Wireless Mouse', 3500, 25),
    ('P-103', 'Headphones', 12000, 0),
    ('P-104', 'Mechanical Keyboard', 9500, 12);


INSERT INTO orders VALUES
    (
        'ORD-1001',
        'C-001',
        date('now', '-5 days'),
        'delivered',
        date('now', '-2 days'),
        'TRK-1001'
    ),
    (
        'ORD-1002',
        'C-002',
        date('now', '-3 days'),
        'shipped',
        NULL,
        'TRK-1002'
    ),
    (
        'ORD-1003',
        'C-003',
        date('now', '-35 days'),
        'delivered',
        date('now', '-30 days'),
        'TRK-1003'
    ),
    (
        'ORD-1004',
        'C-001',
        date('now', '-4 days'),
        'delivered',
        date('now', '-1 day'),
        'TRK-1004'
    ),
    (
        'ORD-1005',
        'C-002',
        date('now'),
        'processing',
        NULL,
        NULL
    );


INSERT INTO order_items VALUES
    ('ORD-1001', 'P-101', 1, 150000),
    ('ORD-1002', 'P-102', 2, 3500),
    ('ORD-1003', 'P-104', 1, 9500),
    ('ORD-1004', 'P-103', 1, 12000),
    ('ORD-1005', 'P-104', 1, 9500);


INSERT INTO policies VALUES
    ('damaged', 'replacement', 7),
    ('damaged', 'refund', 7),
    ('change_of_mind', 'refund', 14);


INSERT INTO support_tickets (
    ticket_id,
    order_id,
    issue,
    status
)
VALUES
    (
        'TKT-1001',
        'ORD-1002',
        'Shipment status inquiry',
        'open'
    ),
    (
        'TKT-1002',
        'ORD-1003',
        'Product usage question',
        'resolved'
    );
