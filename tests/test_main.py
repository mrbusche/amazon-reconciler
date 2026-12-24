import pandas as pd

from amazon_reconciler.main import load_statement, reconcile


def test_load_statement_filters_amazon_rows(tmp_path):
    statement_path = tmp_path / 'statement.csv'
    pd.DataFrame(
        [
            {
                'Trans. Date': '2026-03-01',
                'Post Date': '2026-03-02',
                'Description': 'AMAZON MARKETPLACE',
                'Amount': '12.50',
            },
            {
                'Trans. Date': '2026-03-03',
                'Post Date': '2026-03-04',
                'Description': 'GROCERY STORE',
                'Amount': '8.00',
            },
            {
                'Trans. Date': '2026-03-05',
                'Post Date': '2026-03-06',
                'Description': 'KINDLE UNLIMITED',
                'Amount': '9.99',
            },
        ]
    ).to_csv(statement_path, index=False)

    result = load_statement(statement_path)

    assert result['Description'].tolist() == ['AMAZON MARKETPLACE', 'KINDLE UNLIMITED']
    assert result['Amount'].tolist() == [12.5, 9.99]
    assert pd.api.types.is_datetime64_any_dtype(result['Trans. Date'])


def test_reconcile_matches_and_reports_unmatched_transactions():
    statement = pd.DataFrame(
        [
            {
                'Trans. Date': pd.Timestamp('2026-03-01'),
                'Amount': 12.5,
                'Description': 'AMAZON MARKETPLACE',
            },
            {
                'Trans. Date': pd.Timestamp('2026-03-01'),
                'Amount': 4.0,
                'Description': 'AMZN DIGITAL',
            },
        ]
    )
    amazon = pd.DataFrame(
        [
            {
                'order_id': 'order-1',
                'transaction_date': pd.Timestamp('2026-03-03'),
                'amount': 12.5,
                'seller': 'Amazon',
            },
            {
                'order_id': 'order-2',
                'transaction_date': pd.Timestamp('2026-03-02'),
                'amount': 2.0,
                'seller': None,
            },
        ]
    )

    result = reconcile(statement, amazon)

    assert result['Status'].tolist() == [
        'MATCHED',
        'UNMATCHED_CARD_CHARGE',
        'UNMATCHED_AMAZON_TRANSACTION',
    ]
    assert result.loc[0, 'Amazon Order ID'] == 'order-1'
    assert result.loc[0, 'Notes'] == 'Matched transaction | Seller: Amazon'
    assert 'No matching order amount found' in result.loc[1, 'Notes']
    assert result.loc[2, 'Amazon Order ID'] == 'order-2'
