"""MCP server exposing four tools for TheMealDB API."""

from __future__ import annotations

import logging
import sys
from typing import Any

import httpx
from mcp.server.fastmcp import FastMCP


API_BASE_URL = "https://www.themealdb.com/api/json/v1/1"
REQUEST_TIMEOUT_SECONDS = 10.0

# STDIO MCP servers must never log to stdout.
logging.basicConfig(
    level=logging.INFO,
    stream=sys.stderr,
    format="%(asctime)s %(levelname)s %(message)s",
)
logger = logging.getLogger(__name__)

mcp = FastMCP("meals")


async def request_mealdb(
    endpoint: str,
    params: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Request JSON from TheMealDB with a bounded timeout."""

    url = f"{API_BASE_URL}/{endpoint}"

    try:
        async with httpx.AsyncClient(
            timeout=REQUEST_TIMEOUT_SECONDS,
        ) as client:
            response = await client.get(url, params=params)
            response.raise_for_status()
            result = response.json()
    except httpx.TimeoutException as error:
        logger.error("TheMealDB request timed out: %s", url)
        raise RuntimeError(
            "TheMealDB request timed out."
        ) from error
    except httpx.HTTPError as error:
        logger.error("TheMealDB HTTP error: %s", error)
        raise RuntimeError(
            "TheMealDB request failed."
        ) from error
    except ValueError as error:
        logger.error("TheMealDB returned invalid JSON.")
        raise RuntimeError(
            "TheMealDB returned invalid JSON."
        ) from error

    if not isinstance(result, dict):
        raise RuntimeError(
            "TheMealDB returned an unexpected response."
        )

    return result


def validate_limit(limit: int, maximum: int) -> None:
    """Validate a result limit."""

    if not 1 <= limit <= maximum:
        raise ValueError(
            f"limit must be between 1 and {maximum}."
        )


def format_meal_details(meal: dict[str, Any]) -> dict[str, Any]:
    """Convert a MealDB record into the required recipe shape."""

    ingredients: list[dict[str, str]] = []

    for number in range(1, 21):
        ingredient = str(
            meal.get(f"strIngredient{number}") or ""
        ).strip()
        measure = str(
            meal.get(f"strMeasure{number}") or ""
        ).strip()

        if ingredient:
            ingredients.append(
                {
                    "name": ingredient,
                    "measure": measure,
                }
            )

    return {
        "id": meal.get("idMeal"),
        "name": meal.get("strMeal"),
        "category": meal.get("strCategory"),
        "area": meal.get("strArea"),
        "instructions": meal.get("strInstructions"),
        "image": meal.get("strMealThumb"),
        "source": meal.get("strSource"),
        "youtube": meal.get("strYoutube"),
        "ingredients": ingredients,
    }


@mcp.tool()
async def search_meals_by_name(
    query: str,
    limit: int = 5,
) -> list[dict[str, Any]] | dict[str, Any]:
    """Search for meals by name and return up to 25 results."""

    clean_query = query.strip()

    if not clean_query:
        raise ValueError("query cannot be blank.")

    validate_limit(limit, 25)

    result = await request_mealdb(
        "search.php",
        {"s": clean_query},
    )
    meals = result.get("meals")

    if meals is None:
        return {
            "meals": [],
            "message": "no matches",
        }

    return [
        {
            "id": meal.get("idMeal"),
            "name": meal.get("strMeal"),
            "area": meal.get("strArea"),
            "category": meal.get("strCategory"),
            "thumb": meal.get("strMealThumb"),
        }
        for meal in meals[:limit]
    ]


@mcp.tool()
async def meals_by_ingredient(
    ingredient: str,
    limit: int = 12,
) -> list[dict[str, Any]] | dict[str, Any]:
    """Find meals containing a specified main ingredient."""

    clean_ingredient = ingredient.strip()

    if not clean_ingredient:
        raise ValueError("ingredient cannot be blank.")

    validate_limit(limit, 25)

    result = await request_mealdb(
        "filter.php",
        {"i": clean_ingredient},
    )
    meals = result.get("meals")

    if meals is None:
        return {
            "meals": [],
            "message": "no matches",
        }

    return [
        {
            "id": meal.get("idMeal"),
            "name": meal.get("strMeal"),
            "thumb": meal.get("strMealThumb"),
        }
        for meal in meals[:limit]
    ]


@mcp.tool()
async def random_meal() -> dict[str, Any]:
    """Return one randomly selected meal with full details."""

    result = await request_mealdb("random.php")
    meals = result.get("meals")

    if not meals:
        return {
            "meal": None,
            "message": "no meal returned",
        }

    return format_meal_details(meals[0])


@mcp.tool()
async def meal_details(id: str) -> dict[str, Any]:
    """Return complete recipe details for one numeric meal ID."""

    clean_id = id.strip()

    if not clean_id or not clean_id.isdigit():
        raise ValueError(
            "id must contain only digits."
        )

    result = await request_mealdb(
        "lookup.php",
        {"i": clean_id},
    )
    meals = result.get("meals")

    if not meals:
        return {
            "meal": None,
            "message": "no matches",
        }

    return format_meal_details(meals[0])


if __name__ == "__main__":
    mcp.run(transport="stdio")