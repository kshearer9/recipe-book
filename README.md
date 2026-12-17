# Recipe Helper

A small command-line app that helps you decide what to cook. It suggests recipes from a folder of text files in three ways:

- **Ingredients**: enter what you have, and it lists the recipes that use the most of them
- **Categories**: pick a cuisine or type of dish (e.g. Italian, Salad, Noodle)
- **Random**: suggests recipes at random until one appeals

When you choose a recipe, it prints the ingredients and directions.

## Running it

Requires Python 3.15+.

First time, from the project folder:

```bash
python3 -m venv .venv
source .venv/bin/activate
python3 -m pip install -r requirements.txt
python3 -m nltk.downloader wordnet
```

Then (running `source .venv/bin/activate` again in each new terminal):

```bash
python3 recipe_helper.py
```

To run the tests:

```bash
python3 -m pytest
```

## Adding a recipe

The `recipes/` folder has a few examples to try. To use your own, create a folder called `my-recipes/` and add a `.txt` file for each recipe. They are picked up automatically, and Git ignores the folder so they stay on your computer.

### From Recipe Keeper

If you use the Recipe Keeper app, export your recipes as HTML and put `recipes.html` in a folder called `recipe-keeper-export/`. The next time you start the app, it makes a text file for each recipe in `my-recipes/`.

When you export again, replace the old `recipes.html`. The app spots the newer export, adds any new recipes and updates any that have changed. You can also run the import on its own with `python3 import_recipes.py`.

### By hand

Use this format:

```
Recipe Name

Courses: Main Dish
Categories: Italian, Pasta
Source: https://example.com
Serving size: 2

Ingredients
200g pasta
1 onion

Sauce:
2 tbsp tomato puree

Directions
1. First step.

2. Second step.
```

The first line is the recipe name. `Categories` is a comma-separated list. Lines ending in `:` inside the ingredients section are treated as sub-headings.

## Ideas

- Scale ingredients to a different serving size
