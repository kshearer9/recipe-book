# Turns a Recipe Keeper export (recipes.html) into one text file per recipe, ready for recipe_helper.py

import re
import unicodedata
from pathlib import Path

from bs4 import BeautifulSoup

# The export has its own folder, because replacing it with a newer one would wipe anything else in there
EXPORT_FILE = Path(__file__).parent / "recipe-keeper-export" / "recipes.html"
RECIPE_DIR = Path(__file__).parent / "my-recipes"
# Remembers which export was imported last, so the same one isn't imported every time
LAST_IMPORT_FILE = RECIPE_DIR / ".last_import"


def get_text(recipe, field):
	"""The text of one field, such as the name or source, or "" if it's missing."""
	tag = recipe.find(itemprop=field)
	return " ".join(tag.get_text().split()) if tag else ""


def get_lines(recipe, field):
	"""The lines of a longer field, such as the ingredients, without blank lines at either end."""
	tag = recipe.find(itemprop=field)
	if not tag:
		return []
	text = "\n".join(p.get_text().replace("\xa0", " ").strip() for p in tag.find_all("p"))
	return text.strip().split("\n")


def recipe_to_text(recipe):
	"""Lays out a recipe in the format recipe_helper.py reads."""
	courses = [tag.get_text().strip() for tag in recipe.find_all("span", itemprop="recipeCourse")]
	categories = [tag["content"].strip() for tag in recipe.find_all("meta", itemprop="recipeCategory")]
	lines = [
		get_text(recipe, "name"),
		"",
		f"Courses: {', '.join(courses)}",
		f"Categories: {', '.join(categories)}",
		f"Source: {get_text(recipe, 'recipeSource')}",
		f"Serving size: {get_text(recipe, 'recipeYield')}",
		"",
		"Ingredients",
		*get_lines(recipe, "recipeIngredients"),
		"",
		"Directions",
		*get_lines(recipe, "recipeDirections"),
	]
	return "\n".join(lines) + "\n"


def make_file_name(name):
	"""Turns a recipe name into a file name, e.g. "Za'atar Cacio e Pepe" becomes "zaatar_cacio_e_pepe"."""
	# Split accented letters into letter + accent, then drop anything that isn't plain text
	plain = unicodedata.normalize("NFKD", name).encode("ascii", "ignore").decode()
	plain = plain.lower().replace("'", "")
	return re.sub(r"[^a-z0-9]+", "_", plain).strip("_")


def read_export(html):
	"""Returns a dictionary of file names and recipe text from the whole export."""
	soup = BeautifulSoup(html, "html.parser")
	files = {}
	for recipe in soup.find_all(class_="recipe-details"):
		base = make_file_name(get_text(recipe, "name"))
		# Two recipes can share a name, so number any repeats
		file_name = base
		number = 2
		while f"{file_name}.txt" in files:
			file_name = f"{base}_{number}"
			number += 1
		files[f"{file_name}.txt"] = recipe_to_text(recipe)
	return files


def save_recipes(files, folder):
	"""Writes new and changed recipes. Returns the names of the new, updated and not-in-export files."""
	existing = {path.name for path in folder.glob("*.txt")}
	new, updated = [], []
	for file_name, text in files.items():
		path = folder / file_name
		if file_name not in existing:
			new.append(file_name)
		elif path.read_text(encoding="utf-8") != text:
			updated.append(file_name)
		else:
			continue
		path.write_text(text, encoding="utf-8")
	return new, updated, sorted(existing - set(files))


def import_recipes():
	"""Imports the export and prints what changed."""
	files = read_export(EXPORT_FILE.read_text(encoding="utf-8"))
	if not files:
		print("No recipes found in the export, so nothing was changed.")
		return

	RECIPE_DIR.mkdir(exist_ok=True)
	new, updated, not_in_export = save_recipes(files, RECIPE_DIR)
	LAST_IMPORT_FILE.write_text(get_export_time())
	print(f"Read {len(files)} recipes: {len(new)} new, {len(updated)} updated.")
	for heading, names in (("New", new), ("Updated", updated), ("Not in this export (left alone)", not_in_export)):
		if names:
			print(f"\n{heading}:")
			print("\n".join(names))


def get_export_time():
	"""When the export was last changed, as text."""
	return str(EXPORT_FILE.stat().st_mtime)


def import_if_needed():
	"""Imports the export only if there is one and it isn't the one imported last time."""
	if not EXPORT_FILE.exists():
		return
	if LAST_IMPORT_FILE.exists() and LAST_IMPORT_FILE.read_text() == get_export_time():
		return
	import_recipes()


def main():
	if EXPORT_FILE.exists():
		import_recipes()
	else:
		print(f"Couldn't find {EXPORT_FILE}. Export your recipes from Recipe Keeper as HTML and put recipes.html there.")


if __name__ == "__main__":
	main()
