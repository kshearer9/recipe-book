# A programme which asks which ingredients you have and suggests recipes you could make

import random
import re
import unicodedata
from fractions import Fraction
from pathlib import Path

import pyfiglet
from nltk.stem import WordNetLemmatizer

from import_recipes import import_if_needed

# Example recipes, plus an optional folder of your own that Git ignores
RECIPE_DIRS = [Path(__file__).parent / "recipes", Path(__file__).parent / "my-recipes"]
DIVIDER = "------------------------------------------------------------"
LEMMATIZER = WordNetLemmatizer()
UNITS = "g|kg|ml|l|litre|oz|lb|pound|tsp|teaspoon|tbsp|tablespoon|cup|tin|can|jar|bunch|handful|head|block|stick|punnet"
FRACTIONS = "½⅓⅔¼¾⅕⅖⅗⅘⅙⅚⅛⅜⅝⅞"
NUMBER = rf"[\d{FRACTIONS}./–-]+"
INGREDIENT_PATTERN = re.compile(
	rf"(?P<amount>{NUMBER}(?: {NUMBER})?)?\s*"
	rf"(?P<unit>(?:{UNITS})(?:e?s)?\b)?\.?\s*"
	r"(?P<name>.+)",
	re.IGNORECASE,
)


def parse_serving_size(text):
	"""Returns the number of servings, using the middle of a range, or None if there isn't a number."""
	serving_range = re.search(r"(\d+)\s*(?:[-–]|to)\s*(\d+)", text)
	if serving_range:
		low = int(serving_range.group(1))
		high = int(serving_range.group(2))
		return int((low + high) / 2)
	result = re.search(r"\d+", text)
	if result:
		return int(result.group())
	return None


class Recipe:
	"""Reads a recipe text file and stores its name, details, ingredients and directions."""

	def __init__(self, recipe_file):
		# Defaults, so a file missing one of these lines doesn't crash the programme later
		self.categories = []
		self.serving_size = None
		# Every line of the ingredients section, including sub-headings, for printing
		self.ingredient_lines = []
		directions = []

		with open(recipe_file, encoding="utf-8") as f:
			lines = [line.rstrip() for line in f]

		self.name = lines[0].strip()
		section = None
		for line in lines[1:]:
			stripped = line.strip()
			if stripped.startswith("Categories:"):
				self.categories = [c.strip() for c in stripped.removeprefix("Categories:").split(",") if c.strip()]
			elif stripped.startswith("Serving size:"):
				self.serving_size = parse_serving_size(stripped.removeprefix("Serving size:"))
			elif stripped == "Ingredients":
				section = "ingredients"
			elif stripped == "Directions":
				section = "directions"
			elif section == "ingredients":
				self.ingredient_lines.append(stripped)
			elif section == "directions":
				directions.append(line)

		# Drop blank lines left at the end of the ingredients section
		while self.ingredient_lines and not self.ingredient_lines[-1]:
			self.ingredient_lines.pop()
		self.directions = "\n".join(directions).strip()

	@property
	def ingredients(self):
		"""The actual ingredients, without blank lines or sub-headings such as 'Sauce:'."""
		return [line for line in self.ingredient_lines if line and not line.endswith(":")]


def load_recipes(folders=RECIPE_DIRS):
	return [Recipe(path) for folder in folders for path in sorted(folder.glob("*.txt"))]


def ask_yes_no(question):
	"""Keep asking until the user answers y or n. Returns True for yes."""
	while True:
		answer = input(f"\n{question} - y/n: ").strip().lower()
		if answer in ("y", "yes"):
			return True
		if answer in ("n", "no"):
			return False
		print('Please type "y" or "n".')


def offer_recipes(recipe_list):
	"""Suggest recipes one at a time and print the first one the user says yes to."""
	for recipe in recipe_list:
		if ask_yes_no(f"How about {recipe.name}?"):
			print_recipe(recipe)
			return True
	return False


def split_ingredient(line):
	"""
	Takes a line from a recipe and gives back a dictionary with the amount, unit and name.
	e.g. '200g pasta'	->	amount = '200', unit = 'g', name = 'pasta'
	"""
	result = INGREDIENT_PATTERN.prefixmatch(line)
	return result.groupdict()


def piece_to_number(text):
	"""Turns one piece of an amount into a number, e.g. "½" or "1/2" becomes 0.5."""
	fraction = text in FRACTIONS
	if fraction:
		return unicodedata.numeric(text)
	else:
		return float(Fraction(text))


def parse_amount(amount):
	"""Turns an amount into a number, using the middle of a range, or None if there isn't one."""
	if not amount:
		return None
	amount = amount.rstrip(" –-")
	sides = re.split(r"[–-]", amount)
	if len(sides) > 1:
		low, high = sides[0], sides[1]
		mid_range = (parse_amount(low) + parse_amount(high)) / 2
		return mid_range
	pieces = re.findall(rf"[\d/.]+|[{FRACTIONS}]", amount)
	return sum(piece_to_number(piece) for piece in pieces)


def lemmatise(text):
	"""Puts every word in its dictionary form, e.g. "2 Red Onions" becomes "2 red onion"."""
	words = re.findall(r"\w+", text.lower())
	return " ".join(LEMMATIZER.lemmatize(word) for word in words)


def matches_ingredient(user_ingredient, line):
	"""Whether a recipe line contains the ingredient as a whole word or phrase."""
	return f" {lemmatise(user_ingredient)} " in f" {lemmatise(line)} "


def count_matches(recipe, user_ingredients):
	"""How many of the user's ingredients appear in the recipe (each counted once)."""
	return sum(
		any(matches_ingredient(ingredient, line) for line in recipe.ingredients)
		for ingredient in user_ingredients
	)


def ingredient_method(recipes):
	"""Asks what ingredients the user has and suggests recipes using the most of them."""
	answer = input("\nCan I ask what ingredients you have at the moment? (separated by commas) ")
	user_ingredients = [i.strip() for i in answer.lower().split(",") if i.strip()]

	matches = []
	for recipe in recipes:
		count = count_matches(recipe, user_ingredients)
		if count:
			matches.append((recipe, count))
	matches.sort(key=lambda pair: pair[1], reverse=True)

	if not matches:
		print("\nSorry! We found no recipes with your ingredients.")
		return
	plural = "recipes" if len(matches) > 1 else "recipe"
	print(f"\nGreat! We found {len(matches)} {plural} in our book that you might like:\n")
	total = len(user_ingredients)
	for recipe, count in matches:
		if total == 1:
			print(f"{recipe.name} - uses your ingredient.")
		else:
			print(f"{recipe.name} - uses {count} of your {total} ingredients.")
	offer_recipes([recipe for recipe, _ in matches])


def categories_method(recipes):
	"""Lists the categories and lets the user pick recipes from one."""
	all_categories = sorted({category for recipe in recipes for category in recipe.categories})
	print("\nOkay. The categories we have available are:\n")
	print("\n".join(all_categories))

	while True:
		choice = input("\nWhat do you fancy? ").strip().lower()
		recipe_list = [r for r in recipes if choice in (c.lower() for c in r.categories)]
		if recipe_list:
			break
		print("Sorry, we don't have that category. Please pick one from the list above.")

	print(f"\nThe recipes in the {choice} category are as follows:")
	for recipe in recipe_list:
		print(recipe.name)
	offer_recipes(recipe_list)


def random_method(recipes):
	"""Suggests recipes in a random order until the user picks one."""
	shuffled = random.sample(recipes, len(recipes))
	if offer_recipes(shuffled):
		return

	print("\nSorry, you got to the end of our list of recipes :(")
	if not ask_yes_no("Would you like to try any of the above?"):
		print("\nOkay, sorry about that. Maybe next time!\n")
		return
	recipes_by_name = {recipe.name.lower(): recipe for recipe in recipes}
	while True:
		which = input("\nWhich one would you like? ").strip().lower()
		if which in recipes_by_name:
			print_recipe(recipes_by_name[which])
			return
		print("Sorry, we couldn't find that one. Please type the name as shown above.")


def print_recipe(recipe):
	print("\n" + pyfiglet.figlet_format(recipe.name, font="italic"))
	print(DIVIDER + "\n")
	if recipe.serving_size:
		print(f"Serving Size: {recipe.serving_size}")
		print("\n" + DIVIDER + "\n")
	print("\n".join(recipe.ingredient_lines))
	print("\n" + DIVIDER + "\n")
	print(recipe.directions + "\n")
	print("Hope You Enjoy!\n")


def main():
	import_if_needed()
	recipes = load_recipes()
	methods = {
		"ingredients": ingredient_method,
		"categories": categories_method,
		"random": random_method,
	}

	print(DIVIDER + "\n")
	print(pyfiglet.figlet_format("Recipe Helper"))
	print(f"""{DIVIDER}
\nWelcome to the Recipe Helper :)
\nAre you struggling to decide what to cook?
Let us help you!
\nWe can offer recipes based on ingredients you already have, offer some cuisines or categories to choose from, or suggest some totally random recipes!\n""")

	prompt = "Would you like ingredients, categories or random? "
	while True:
		preferred_method = input(prompt).strip().lower()
		for keyword, method in methods.items():
			if keyword in preferred_method:
				method(recipes)
				return
		prompt = "\nSorry, what you entered has not been recognised, please try again: "


if __name__ == "__main__":
	try:
		main()
	except (KeyboardInterrupt, EOFError):
		# Ctrl+C or Ctrl+D: exit quietly instead of showing a Python error
		print("\n\nGoodbye!")
