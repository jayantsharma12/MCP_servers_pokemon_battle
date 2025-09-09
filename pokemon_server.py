#!/usr/bin/env python3
"""
Pokemon MCP Server implementation
- Data models: Pokemon, Move, BattlePokemon
- Data store: PokemonData
- Battle engine: BattleSimulator
- Async MCP-like server: list/read resources, list/call tools
- Optional public dataset integration via PokeAPI with caching
"""

from __future__ import annotations

from dataclasses import dataclass, asdict
from typing import Dict, List, Optional, Any
import json
import random
import re

try:
    import requests  # Optional; used for public dataset integration
except Exception:  # pragma: no cover
    requests = None  # type: ignore

# ---------------------------
# Data Models
# ---------------------------

@dataclass
class Move:
    name: str
    type: str
    power: int
    accuracy: int
    pp: int
    category: str = "Special"  # Physical/Special/Status
    effect: Optional[str] = None
    status_effect: Optional[str] = None  # burn/poison/paralysis/sleep


@dataclass
class Pokemon:
    name: str
    hp: int
    attack: int
    defense: int
    sp_attack: int
    sp_defense: int
    speed: int
    type1: str
    type2: Optional[str] = None
    abilities: List[str] = None
    moves: List[str] = None
    evolution_info: Optional[str] = None


@dataclass
class BattlePokemon:
    pokemon: Pokemon
    current_hp: int
    status: Optional[str] = None  # burn/poison/paralysis/sleep
    status_turns: int = 0

    @property
    def name(self) -> str:
        return self.pokemon.name


# ---------------------------
# Data Store
# ---------------------------

class PokemonData:
    def __init__(self) -> None:
        self.moves: Dict[str, Move] = {}
        self.pokemon: Dict[str, Pokemon] = {}
        self.type_chart: Dict[str, Dict[str, float]] = {}
        self._seed_data()

    def _seed_data(self) -> None:
        # Minimal type chart (cover tests and common interactions)
        types = [
            "Normal", "Fire", "Water", "Electric", "Grass", "Ice", "Fighting",
            "Poison", "Ground", "Flying", "Psychic", "Bug", "Rock", "Ghost",
            "Dragon", "Dark", "Steel", "Fairy"
        ]
        self.type_chart = {t: {tt: 1.0 for tt in types} for t in types}

        # Customize key interactions used in tests/examples
        def set_eff(att: str, def_: str, mult: float) -> None:
            self.type_chart[att][def_] = mult

        # Fire
        set_eff("Fire", "Grass", 2.0)
        set_eff("Fire", "Water", 0.5)
        set_eff("Fire", "Rock", 0.5)
        set_eff("Fire", "Ice", 2.0)
        set_eff("Fire", "Steel", 2.0)
        # Water
        set_eff("Water", "Fire", 2.0)
        set_eff("Water", "Grass", 0.5)
        set_eff("Water", "Rock", 2.0)
        set_eff("Water", "Ground", 2.0)
        # Electric
        set_eff("Electric", "Water", 2.0)
        set_eff("Electric", "Flying", 2.0)
        set_eff("Electric", "Ground", 0.0)
        # Grass
        set_eff("Grass", "Water", 2.0)
        set_eff("Grass", "Fire", 0.5)
        set_eff("Grass", "Ground", 2.0)
        set_eff("Grass", "Flying", 0.5)
        # Psychic
        set_eff("Psychic", "Fighting", 2.0)
        set_eff("Psychic", "Poison", 2.0)
        set_eff("Psychic", "Dark", 0.5)
        # Ghost
        set_eff("Ghost", "Ghost", 2.0)
        set_eff("Ghost", "Psychic", 2.0)
        set_eff("Ghost", "Normal", 0.0)
        # Fighting
        set_eff("Fighting", "Rock", 2.0)
        set_eff("Fighting", "Dark", 2.0)
        set_eff("Fighting", "Ice", 2.0)

        # Moves (lowercase keys)
        def add_move(m: Move) -> None:
            self.moves[m.name.lower().replace(" ", "_")] = m

        add_move(Move("Thunderbolt", "Electric", 90, 100, 15, "Special"))
        add_move(Move("Quick Attack", "Normal", 40, 100, 30, "Physical"))
        add_move(Move("Flamethrower", "Fire", 90, 100, 15, "Special"))
        add_move(Move("Fire Blast", "Fire", 110, 85, 5, "Special"))
        add_move(Move("Hydro Pump", "Water", 110, 80, 5, "Special"))
        add_move(Move("Water Gun", "Water", 40, 100, 25, "Special"))
        add_move(Move("Vine Whip", "Grass", 45, 100, 25, "Physical"))
        add_move(Move("Solar Beam", "Grass", 120, 100, 10, "Special"))
        add_move(Move("Psychic", "Psychic", 90, 100, 10, "Special"))
        add_move(Move("Shadow Ball", "Ghost", 80, 100, 15, "Special"))
        add_move(Move("Rock Slide", "Rock", 75, 90, 10, "Physical"))
        add_move(Move("Earthquake", "Ground", 100, 100, 10, "Physical"))
        add_move(Move("Air Slash", "Flying", 75, 95, 15, "Special"))
        add_move(Move("Ice Beam", "Ice", 90, 100, 10, "Special"))
        add_move(Move("Thunder Wave", "Electric", 0, 90, 20, "Status", status_effect="paralysis"))
        add_move(Move("Will-O-Wisp", "Fire", 0, 85, 15, "Status", status_effect="burn"))
        add_move(Move("Toxic", "Poison", 0, 90, 10, "Status", status_effect="poison"))
        add_move(Move("Sleep Powder", "Grass", 0, 75, 15, "Status", status_effect="sleep"))

        # Pokemon (lowercase keys)
        def add_pokemon(p: Pokemon) -> None:
            key = p.name.lower()
            if p.abilities is None:
                p.abilities = []
            if p.moves is None:
                p.moves = []
            self.pokemon[key] = p

        add_pokemon(Pokemon(
            name="Pikachu", hp=35, attack=55, defense=40, sp_attack=50, sp_defense=50, speed=90,
            type1="Electric", abilities=["Static"], moves=["Thunderbolt", "Quick Attack"],
            evolution_info="Evolves from Pichu; Evolves to Raichu with Thunder Stone"
        ))
        add_pokemon(Pokemon(
            name="Charizard", hp=78, attack=84, defense=78, sp_attack=109, sp_defense=85, speed=100,
            type1="Fire", type2="Flying", abilities=["Blaze"],
            moves=["Flamethrower", "Air Slash", "Dragon Claw", "Fire Blast"],
            evolution_info="Final evolution of Charmander"
        ))
        add_pokemon(Pokemon(
            name="Blastoise", hp=79, attack=83, defense=100, sp_attack=85, sp_defense=105, speed=78,
            type1="Water", abilities=["Torrent"],
            moves=["Hydro Pump", "Water Gun", "Ice Beam"],
            evolution_info="Final evolution of Squirtle"
        ))
        add_pokemon(Pokemon(
            name="Venusaur", hp=80, attack=82, defense=83, sp_attack=100, sp_defense=100, speed=80,
            type1="Grass", type2="Poison", abilities=["Overgrow"],
            moves=["Vine Whip", "Solar Beam", "Sleep Powder", "Toxic"],
            evolution_info="Final evolution of Bulbasaur"
        ))
        add_pokemon(Pokemon(
            name="Alakazam", hp=55, attack=50, defense=45, sp_attack=135, sp_defense=95, speed=120,
            type1="Psychic", abilities=["Synchronize"],
            moves=["Psychic", "Shadow Ball", "Thunder Wave"],
            evolution_info="Evolves from Kadabra via trade"
        ))
        add_pokemon(Pokemon(
            name="Gengar", hp=60, attack=65, defense=60, sp_attack=130, sp_defense=75, speed=110,
            type1="Ghost", type2="Poison", abilities=["Cursed Body"],
            moves=["Shadow Ball", "Will-O-Wisp", "Sludge Bomb"],
            evolution_info="Evolves from Haunter via trade"
        ))

    # Public API used by tests/examples
    def get_pokemon(self, name: str) -> Optional[Pokemon]:
        if not name:
            return None
        key = name.strip().lower()
        return self.pokemon.get(key)

    def get_all_pokemon(self) -> List[Pokemon]:
        return list(self.pokemon.values())

    def get_move(self, name: str) -> Optional[Move]:
        if not name:
            return None
        key = name.strip().lower().replace(" ", "_")
        return self.moves.get(key)

    def get_type_effectiveness(self, attack_type: str, defend_type: str) -> float:
        return self.type_chart.get(attack_type, {}).get(defend_type, 1.0)


# ---------------------------
# Public Dataset Integration (PokeAPI)
# ---------------------------

class PokeAPIClient:
    base_url = "https://pokeapi.co/api/v2"

    def __init__(self) -> None:
        self._pokemon_cache: Dict[str, Any] = {}
        self._move_cache: Dict[str, Any] = {}
        self._species_cache: Dict[str, Any] = {}

    def _get(self, path: str) -> Optional[dict]:
        if requests is None:
            return None
        try:
            resp = requests.get(self.base_url + path, timeout=10)
            if resp.status_code == 200:
                return resp.json()
            return None
        except Exception:
            return None

    def get_pokemon(self, name: str) -> Optional[dict]:
        key = name.strip().lower()
        if not key:
            return None
        if key in self._pokemon_cache:
            return self._pokemon_cache[key]
        data = self._get(f"/pokemon/{key}")
        if data is not None:
            self._pokemon_cache[key] = data
        return data

    def get_move(self, name: str) -> Optional[dict]:
        key = name.strip().lower().replace(" ", "-")
        if not key:
            return None
        if key in self._move_cache:
            return self._move_cache[key]
        data = self._get(f"/move/{key}")
        if data is not None:
            self._move_cache[key] = data
        return data

    def get_species(self, name: str) -> Optional[dict]:
        key = name.strip().lower()
        if not key:
            return None
        if key in self._species_cache:
            return self._species_cache[key]
        data = self._get(f"/pokemon-species/{key}")
        if data is not None:
            self._species_cache[key] = data
        return data


# ---------------------------
# Battle Simulator
# ---------------------------

class BattleSimulator:
    def __init__(self, data: PokemonData) -> None:
        self.data = data
        self.battle_log: List[str] = []
        self.turn_limit: int = 200

    def log(self, message: str) -> None:
        self.battle_log.append(message)

    def calculate_damage(self, attacker: BattlePokemon, defender: BattlePokemon, move: Move) -> int:
        if move.power == 0:
            return 0

        # Accuracy check
        if random.randint(1, 100) > move.accuracy:
            self.log(f"{attacker.name}'s {move.name} missed!")
            return 0

        # Status effects impacting damage
        attack_stat = attacker.pokemon.attack if move.category == "Physical" else attacker.pokemon.sp_attack
        defense_stat = defender.pokemon.defense if move.category == "Physical" else defender.pokemon.sp_defense

        if attacker.status == "burn" and move.category == "Physical":
            attack_stat = max(1, int(attack_stat * 0.5))

        # Base damage formula (simplified)
        level = 50
        base = (((2 * level / 5 + 2) * move.power * attack_stat / max(1, defense_stat)) / 50) + 2

        # STAB
        stab = 1.5 if move.type in (attacker.pokemon.type1, attacker.pokemon.type2) else 1.0

        # Type effectiveness (account for dual types)
        effectiveness = self.data.get_type_effectiveness(move.type, defender.pokemon.type1)
        if defender.pokemon.type2:
            effectiveness *= self.data.get_type_effectiveness(move.type, defender.pokemon.type2)

        # Random factor
        rand_factor = random.uniform(0.85, 1.0)

        damage = int(base * stab * effectiveness * rand_factor)
        damage = max(0, damage)

        if effectiveness == 0.0:
            self.log("It has no effect...")
        elif effectiveness >= 2.0:
            self.log("It's super effective!")
        elif effectiveness <= 0.5 and effectiveness > 0.0:
            self.log("It's not very effective...")

        return max(0, damage)

    def apply_status_effect(self, target: BattlePokemon, status: str) -> str:
        if target.status:
            msg = f"{target.name} is already affected by {target.status}."
            self.log(msg)
            return msg
        status = status.lower()
        if status not in {"burn", "poison", "paralysis", "sleep"}:
            msg = f"Invalid status: {status}"
            self.log(msg)
            return msg
        target.status = status
        # Sleep lasts 1-3 turns, others 3 turns baseline
        target.status_turns = random.randint(1, 3) if status == "sleep" else 3
        msg = f"{target.name} is afflicted by {status}!"
        self.log(msg)
        return msg

    def process_status_effects(self, target: BattlePokemon) -> List[str]:
        messages: List[str] = []
        if not target.status:
            return messages

        status = target.status
        if status == "burn":
            dmg = max(1, target.pokemon.hp // 16)
            target.current_hp = max(0, target.current_hp - dmg)
            messages.append(f"{target.name} is hurt by its burn! (-{dmg} HP)")
        elif status == "poison":
            dmg = max(1, target.pokemon.hp // 8)
            target.current_hp = max(0, target.current_hp - dmg)
            messages.append(f"{target.name} is hurt by poison! (-{dmg} HP)")
        elif status == "paralysis":
            # 25% chance to be fully paralyzed (handled in simulate turn attack roll)
            messages.append(f"{target.name} is paralyzed; it may be unable to move!")
        elif status == "sleep":
            messages.append(f"{target.name} is fast asleep.")

        # Decrement turns and clear if over
        if target.status_turns > 0:
            target.status_turns -= 1
            if target.status_turns == 0 and status != "paralysis":
                target.status = None
                messages.append(f"{target.name} recovered from {status}!")

        for m in messages:
            self.log(m)
        return messages

    def simulate_battle(self, pokemon1: str, pokemon2: str) -> Dict[str, Any]:
        p1_data = self.data.get_pokemon(pokemon1)
        p2_data = self.data.get_pokemon(pokemon2)
        if not p1_data or not p2_data:
            available = [p.name for p in self.data.get_all_pokemon()]
            return {"error": "Invalid Pokemon name", "available_pokemon": available}

        self.battle_log = []
        p1 = BattlePokemon(p1_data, p1_data.hp)
        p2 = BattlePokemon(p2_data, p2_data.hp)

        # Determine move choices: pick the first damaging move if available
        def first_damaging_move(p: Pokemon) -> Move:
            for mv in p.moves:
                m = self.data.get_move(mv)
                if m and m.power > 0:
                    return m
            # fallback to a neutral weak move
            return Move("Tackle", "Normal", 40, 100, 35, "Physical")

        turn = 0
        while p1.current_hp > 0 and p2.current_hp > 0 and turn < self.turn_limit:
            turn += 1
            self.log(f"-- Turn {turn} --")

            # Process start-of-turn status effects
            self.process_status_effects(p1)
            self.process_status_effects(p2)
            if p1.current_hp <= 0 or p2.current_hp <= 0:
                break

            # Determine order by speed
            order: List[BattlePokemon] = [p1, p2]
            if p2.pokemon.speed > p1.pokemon.speed:
                order = [p2, p1]

            for acting in order:
                if p1.current_hp <= 0 or p2.current_hp <= 0:
                    break

                # Sleep prevents acting
                if acting.status == "sleep":
                    self.log(f"{acting.name} is asleep and can't move!")
                    continue

                # Paralysis 25% full para chance
                if acting.status == "paralysis" and random.random() < 0.25:
                    self.log(f"{acting.name} is fully paralyzed and can't move!")
                    continue

                target = p2 if acting is p1 else p1
                selected_move = first_damaging_move(acting.pokemon)
                dmg = self.calculate_damage(acting, target, selected_move)
                target.current_hp = max(0, target.current_hp - dmg)
                self.log(f"{acting.name} used {selected_move.name}! It dealt {dmg} damage.")

                if target.current_hp <= 0:
                    self.log(f"{target.name} fainted!")
                    break

        winner = (
            p1.name if p1.current_hp > 0 and p2.current_hp <= 0 else
            p2.name if p2.current_hp > 0 and p1.current_hp <= 0 else
            "Draw (Turn limit reached)" if turn >= self.turn_limit else
            (p1.name if p1.current_hp > p2.current_hp else p2.name)
        )

        return {
            "winner": winner,
            "total_turns": turn,
            "final_hp": {p1.name: p1.current_hp, p2.name: p2.current_hp},
            "battle_log": self.battle_log[-200:],
        }


# ---------------------------
# Async MCP-like Server
# ---------------------------

@dataclass
class MCPResource:
    uri: str

@dataclass
class MCPTool:
    name: str

@dataclass
class MCPToolResult:
    type: str  # always 'text' in tests
    text: str


class PokemonMCPServer:
    def __init__(self, data: PokemonData, simulator: BattleSimulator) -> None:
        self.data = data
        self.sim = simulator
        self.pokeapi = PokeAPIClient()

    async def list_resources(self) -> List[MCPResource]:
        # Static and public endpoints (public are dynamic templates documented in README)
        return [
            MCPResource("pokemon://database/all"),
            MCPResource("pokemon://database/moves"),
            MCPResource("pokemon://types/effectiveness"),
            MCPResource("pokemon://public/pokemon/{name}"),
            MCPResource("pokemon://public/move/{name}"),
            MCPResource("pokemon://public/species/{name}"),
        ]

    async def read_resource(self, uri: str) -> str:
        if uri == "pokemon://database/all":
            return json.dumps([asdict(p) for p in self.data.get_all_pokemon()])
        if uri == "pokemon://database/moves":
            return json.dumps({k: asdict(v) for k, v in self.data.moves.items()})
        if uri == "pokemon://types/effectiveness":
            return json.dumps(self.data.type_chart)

        # Public dataset endpoints
        m = re.match(r"^pokemon://public/pokemon/(?P<name>[a-zA-Z0-9_-]+)$", uri)
        if m:
            payload = self.pokeapi.get_pokemon(m.group("name"))
            if payload is None:
                raise ValueError("Failed to fetch from PokeAPI (pokemon)")
            return json.dumps(payload)

        m = re.match(r"^pokemon://public/move/(?P<name>[a-zA-Z0-9_-]+)$", uri)
        if m:
            payload = self.pokeapi.get_move(m.group("name"))
            if payload is None:
                raise ValueError("Failed to fetch from PokeAPI (move)")
            return json.dumps(payload)

        m = re.match(r"^pokemon://public/species/(?P<name>[a-zA-Z0-9_-]+)$", uri)
        if m:
            payload = self.pokeapi.get_species(m.group("name"))
            if payload is None:
                raise ValueError("Failed to fetch from PokeAPI (species)")
            return json.dumps(payload)

        raise ValueError(f"Unknown resource: {uri}")

    async def list_tools(self) -> List[MCPTool]:
        return [
            MCPTool("get_pokemon_info"),
            MCPTool("battle_simulation"),
            MCPTool("compare_pokemon"),
        ]

    async def call_tool(self, name: str, arguments: Dict[str, Any]) -> List[MCPToolResult]:
        if name == "get_pokemon_info":
            nm = arguments.get("name", "")
            p = self.data.get_pokemon(nm)
            if not p:
                payload = {"error": "Pokemon not found", "requested": nm}
            else:
                payload = {
                    "name": p.name,
                    "type": p.type1 + (f"/{p.type2}" if p.type2 else ""),
                    "stats": {
                        "HP": p.hp,
                        "Attack": p.attack,
                        "Defense": p.defense,
                        "Sp. Attack": p.sp_attack,
                        "Sp. Defense": p.sp_defense,
                        "Speed": p.speed,
                    },
                    "abilities": p.abilities,
                    "moves": p.moves,
                }
            return [MCPToolResult(type="text", text=json.dumps(payload))]

        if name == "battle_simulation":
            p1 = arguments.get("pokemon1", "")
            p2 = arguments.get("pokemon2", "")
            result = self.sim.simulate_battle(p1, p2)
            return [MCPToolResult(type="text", text=json.dumps(result))]

        if name == "compare_pokemon":
            a = self.data.get_pokemon(arguments.get("pokemon1", ""))
            b = self.data.get_pokemon(arguments.get("pokemon2", ""))
            if not a or not b:
                payload = {"error": "Pokemon not found"}
            else:
                diffs = {
                    "HP": a.hp - b.hp,
                    "Attack": a.attack - b.attack,
                    "Defense": a.defense - b.defense,
                    "Sp. Attack": a.sp_attack - b.sp_attack,
                    "Sp. Defense": a.sp_defense - b.sp_defense,
                    "Speed": a.speed - b.speed,
                }
                payload = {
                    "pokemon1": a.name,
                    "pokemon2": b.name,
                    "stat_differences": diffs,
                }
            return [MCPToolResult(type="text", text=json.dumps(payload))]

        raise ValueError(f"Unknown tool: {name}")


# ---------------------------
# Module-level singletons
# ---------------------------

pokemon_data = PokemonData()
battle_simulator = BattleSimulator(pokemon_data)
server = PokemonMCPServer(pokemon_data, battle_simulator)


if __name__ == "__main__":
    # Simple manual run: print available resources and a sample battle
    import asyncio

    async def demo() -> None:
        res = await server.list_resources()
        print("Resources:", [r.uri for r in res])
        tools = await server.list_tools()
        print("Tools:", [t.name for t in tools])
        print(json.dumps(battle_simulator.simulate_battle("pikachu", "charizard"), indent=2))

    asyncio.run(demo())
