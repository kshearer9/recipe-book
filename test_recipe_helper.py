import pytest

from recipe_helper import (
    Recipe, count_matches, matches_ingredient, load_recipes,
    parse_serving_size, RECIPE_DIRS, split_ingredient, parse_amount
)


@pytest.fixture(scope="module")
def recipes():
	return load_recipes(RECIPE_DIRS[:1])


def make_recipe(tmp_path, text):
	path = tmp_path / "recipe.txt"
	path.write_text(text, encoding="utf-8")
	return Recipe(path)


# --- Reading recipe files ---

def test_all_recipe_files_load(recipes):
	assert len(recipes) > 0
	for recipe in recipes:
		assert recipe.name
		assert recipe.categories, recipe.name
		assert recipe.serving_size, recipe.name
		assert recipe.ingredients, recipe.name
		assert recipe.directions, recipe.name


def test_sub_headings_kept_for_display_but_not_ingredients(tmp_path):
	recipe = make_recipe(tmp_path, "Test Pasta\n\nCategories: Italian, Pasta\nServing size: 2\n\n"
		"Ingredients\n200g pasta\n\nSauce:\n1 onion\n\n\nDirections\n1. Cook it.\n")
	assert recipe.name == "Test Pasta"
	assert recipe.categories == ["Italian", "Pasta"]
	assert recipe.serving_size == 2
	assert recipe.ingredients == ["200g pasta", "1 onion"]
	assert "Sauce:" in recipe.ingredient_lines
	assert recipe.directions == "1. Cook it."


def test_missing_details_use_defaults(tmp_path):
	recipe = make_recipe(tmp_path, "Plain Toast\n\nIngredients\n1 slice bread\n\nDirections\n1. Toast it.\n")
	assert recipe.categories == []
	assert recipe.serving_size is None
	assert recipe.ingredients == ["1 slice bread"]


@pytest.mark.parametrize("text, expected", [
	("2", 2),
	("4 people", 4),
	("2-4", 3),
	("2-3", 2),
	("Serves 4", 4),
	("", None),
	("4 to 6 people", 5),
])
def test_parse_serving_size(text, expected):
	assert parse_serving_size(text) == expected


# --- Ingredient matching ---

@pytest.mark.parametrize("user_ingredient, line", [
	("pea", "100 g Sugar Snap Peas"),
	("peas", "100 g Sugar Snap Peas"),
	("egg", "2 Eggs"),
	("eggs", "1 egg yolk"),
	("tomato", "2 tomatoes"),
	("tomatoes", "1 tomato"),
	("chilli", "2 green chillies, finely chopped"),
	("olive oil", "1 tbsp extra virgin olive oil"),
	("ONION", "1 brown onion"),
	("berry", "100g berries"),
	("berries", "1 berry"),
])
def test_ingredient_matches(user_ingredient, line):
	assert matches_ingredient(user_ingredient, line)


@pytest.mark.parametrize("user_ingredient, line", [
	("pea", "10 g Salted Peanuts"),
	("pea", "100g pearl barley"),
	("egg", "1 aubergine (eggplant)"),
	("oil", "Boil the kettle"),
])
def test_ingredient_does_not_match_part_of_a_word(user_ingredient, line):
	assert not matches_ingredient(user_ingredient, line)


def test_each_user_ingredient_counted_once(tmp_path):
	recipe = make_recipe(tmp_path, "Onion Soup\n\nIngredients\n1 brown onion\n2 spring onions\n1 garlic clove\n\n"
		"Directions\n1. Cook.\n")
	assert count_matches(recipe, ["onion"]) == 1
	assert count_matches(recipe, ["onion", "garlic", "carrot"]) == 2
	assert count_matches(recipe, []) == 0


# --- Splitting ingredients ---

@pytest.mark.parametrize("line, amount, unit, name", [
	("200g pasta", "200", "g", "pasta"),
	("100 g Sugar Snap Peas", "100", "g", "Sugar Snap Peas"),
	("2 bunches broccolini", "2", "bunches", "broccolini"),
	("2½ tbsp olive oil", "2½", "tbsp", "olive oil"),
	("2 1/2 tablespoons tahini", "2 1/2", "tablespoons", "tahini"),
	("1 green pepper", "1", None, "green pepper"),
	("salt", None, None, "salt"),
])
def test_split_ingredient(line, amount, unit, name):
	assert split_ingredient(line) == {"amount": amount, "unit": unit, "name": name}


# --- Turning amounts into numbers ---

@pytest.mark.parametrize("amount, expected", [
	("200", 200),
	("1.5", 1.5),
	("1/2", 0.5),
	("½", 0.5),
	("2½", 2.5),
	("2 1/2", 2.5),
	("2-3", 2.5),
	("200-", 200),
	(None, None),
])
def test_parse_amount(amount, expected):
	assert parse_amount(amount) == expected
	