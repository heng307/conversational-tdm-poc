"""Tests for agent response rendering."""
import pytest
from pytest_regressions.file_regression import FileRegressionFixture

from agent.conversational.renderer import render_response, render_error

TEST_PRODUCT = {
    "name": "Venture X",
    "annual_fee": 395,
    "rewards": ["10x on hotels and rental cars", "5x on flights", "2x on everything else"],
    "features": ["Priority Pass Select", "$300 travel credit", "Global Entry credit"],
    "opening_bonus": "75,000 points after $4,000 spend in first 3 months",
}


def test_render_product_response(file_regression: FileRegressionFixture):
    """Test that product information is rendered correctly."""
    response = render_response(
        intent="benefits",
        data=TEST_PRODUCT,
        format="markdown"
    )
    file_regression.check(response, basename="product_benefits_response", extension=".md")


def test_cost_response_includes_fees():
    """Test that cost responses include the annual fee."""
    response = render_response(
        intent="cost",
        data=TEST_PRODUCT,
        format="markdown"
    )
    assert "Annual Fee" in response
    assert "$395" in response


def test_comparison_response_has_table():
    """Test that comparison responses include a markdown table."""
    response = render_response(
        intent="comparison",
        data={
            "products": [TEST_PRODUCT, {
                "name": "Platinum",
                "annual_fee": 695,
                "rewards": ["5x on flights", "5x on hotels"],
                "features": ["Centurion Lounge", "$200 airline credit"],
            }],
        },
        format="markdown"
    )
    assert "|" in response  # Has table markers
    assert "Venture X" in response
    assert "Platinum" in response


def test_error_response_formatting():
    """Test that error responses are properly formatted."""
    error_msg = "Could not connect to API"
    response = render_error(error_msg, format="markdown")
    assert "Error:" in response
    assert error_msg in response