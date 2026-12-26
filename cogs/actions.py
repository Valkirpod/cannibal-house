import random

import discord
from discord import app_commands
from discord.ext import commands

import db

# To add an action: add an entry here and a button below.
ACTIONS = {
    "scavenge": {
        "label": "Scavenge",
        "food": 3,
        "barricade": -1,
        "summary": "+3 food, -1 barricade",
        "lines": [
            "You slip out and come back with a bag of whatever you could find.",
            "The house two doors down still had a few cans in the back of a cupboard.",
            "Something moved in the dark, but you made it back with food.",
        ],
    },
    "fortify": {
        "label": "Fortify",
        "food": 0,
        "barricade": 2,
        "summary": "+2 barricade",
        "lines": [
            "You nail another board over the window.",
            "You drag the cabinet against the door and wedge it tight.",
            "You work on the barricade until your hands ache.",
        ],
    },
}


class ActionPanel(discord.ui.View):
    def __init__(self, user_id: int):
        super().__init__(timeout=300)
        self.user_id = user_id
        self.result: str | None = None
        self.update_buttons()

    # --- helpers -----------------------------------------------------------

    def player(self):
        return db.get_db().execute(
            "SELECT name, actions_left FROM players WHERE user_id = ?", (self.user_id,)
        ).fetchone()

    def update_buttons(self):
        out_of_actions = self.player()["actions_left"] <= 0
        self.scavenge.disabled = out_of_actions
        self.fortify.disabled = out_of_actions

    def embed(self) -> discord.Embed:
        p = self.player()
        h = db.get_house()
        e = discord.Embed(title=f"{p['name']}: what do you do?", color=0x2B2D31)
        if self.result:
            e.description = self.result
        e.add_field(name="Actions left today", value=str(p["actions_left"]), inline=False)
        e.add_field(name="The house", value=f"Food {h['food']}  ·  Barricade {h['barricade']}", inline=False)
        for a in ACTIONS.values():
            e.add_field(name=a["label"], value=a["summary"], inline=False)
        return e

    async def do(self, interaction: discord.Interaction, key: str):
        a = ACTIONS[key]
        conn = db.get_db()

        # Only spends an action if one is left, so double-clicks can't overspend
        spent = conn.execute(
            "UPDATE players SET actions_left = actions_left - 1 "
            "WHERE user_id = ? AND actions_left > 0",
            (self.user_id,),
        ).rowcount

        if spent:
            conn.execute(
                "UPDATE house SET food = MAX(0, food + ?), barricade = MAX(0, barricade + ?) WHERE id = 1",
                (a["food"], a["barricade"]),
            )
            self.result = random.choice(a["lines"])
        else:
            self.result = "You're out of actions for today."
        conn.commit()

        self.update_buttons()
        await interaction.response.edit_message(embed=self.embed(), view=self)

    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        if interaction.user.id != self.user_id:
            await interaction.response.send_message("This isn't your panel.", ephemeral=True)
            return False
        return True

    # --- buttons -----------------------------------------------------------

    @discord.ui.button(label="Scavenge", style=discord.ButtonStyle.primary)
    async def scavenge(self, interaction: discord.Interaction, button: discord.ui.Button):
        await self.do(interaction, "scavenge")

    @discord.ui.button(label="Fortify", style=discord.ButtonStyle.secondary)
    async def fortify(self, interaction: discord.Interaction, button: discord.ui.Button):
        await self.do(interaction, "fortify")


class Actions(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot

    @app_commands.command(name="act", description="Spend your actions for the day")
    async def act(self, interaction: discord.Interaction):
        row = db.get_db().execute(
            "SELECT name FROM players WHERE user_id = ?", (interaction.user.id,)
        ).fetchone()
        if not row or not row["name"]:
            await interaction.response.send_message(
                "You have no character yet. Use `/character`.", ephemeral=True
            )
            return

        view = ActionPanel(interaction.user.id)
        await interaction.response.send_message(embed=view.embed(), view=view, ephemeral=True)


async def setup(bot: commands.Bot):
    await bot.add_cog(Actions(bot))