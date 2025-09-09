#!/usr/bin/env python3
"""
Unit tests for Pokemon MCP Server
"""

import pytest
import asyncio
import json
from pokemon_server import (
    Pokemon, Move, BattlePokemon, 
    PokemonData, BattleSimulator,
    pokemon_data, battle_simulator,
    server
)

class TestPokemonData:
    """Test Pokemon data management"""
    
    def test_pokemon_creation(self):
        """Test Pokemon object creation"""
        pikachu = Pokemon(
            name="Pikachu",
            hp=35, attack=55, defense=40,
            sp_attack=50, sp_defense=50, speed=90,
            type1="Electric",
            abilities=["Static"],
            moves=["Thunderbolt"]
        )
        
        assert pikachu.name == "Pikachu"
        assert pikachu.hp == 35
        assert pikachu.type1 == "Electric"
        assert "Static" in pikachu.abilities
        assert "Thunderbolt" in pikachu.moves
    
    def test_get_pokemon(self):
        """Test getting Pokemon by name"""
        pikachu = pokemon_data.get_pokemon("pikachu")
        assert pikachu is not None
        assert pikachu.name == "Pikachu"
        assert pikachu.type1 == "Electric"
        
        # Test case insensitive
        charizard = pokemon_data.get_pokemon("CHARIZARD")
        assert charizard is not None
        assert charizard.name == "Charizard"
        
        # Test non-existent Pokemon
        missing = pokemon_data.get_pokemon("mewtwo")
        assert missing is None
    
    def test_get_all_pokemon(self):
        """Test getting all Pokemon"""
        all_pokemon = pokemon_data.get_all_pokemon()
        assert len(all_pokemon) >= 6  # We have at least 6 Pokemon
        
        pokemon_names = [p.name for p in all_pokemon]
        assert "Pikachu" in pokemon_names
        assert "Charizard" in pokemon_names
    
    def test_get_move(self):
        """Test getting move by name"""
        thunderbolt = pokemon_data.get_move("thunderbolt")
        assert thunderbolt is not None
        assert thunderbolt.name == "Thunderbolt"
        assert thunderbolt.type == "Electric"
        assert thunderbolt.power == 90
        
        # Test move with spaces
        quick_attack = pokemon_data.get_move("quick attack")
        assert quick_attack is not None
        assert quick_attack.name == "Quick Attack"
    
    def test_type_effectiveness(self):
        """Test type effectiveness calculations"""
        # Water vs Fire should be super effective
        effectiveness = pokemon_data.get_type_effectiveness("Water", "Fire")
        assert effectiveness == 2.0
        
        # Electric vs Ground should be no effect
        effectiveness = pokemon_data.get_type_effectiveness("Electric", "Ground")
        assert effectiveness == 0.0
        
        # Normal vs Normal should be normal effectiveness
        effectiveness = pokemon_data.get_type_effectiveness("Normal", "Normal")
        assert effectiveness == 1.0

class TestBattleSimulator:
    """Test battle simulation"""
    
    def test_damage_calculation(self):
        """Test damage calculation"""
        # Create test Pokemon
        pikachu_data = pokemon_data.get_pokemon("pikachu")
        charizard_data = pokemon_data.get_pokemon("charizard")
        
        pikachu = BattlePokemon(pikachu_data, pikachu_data.hp)
        charizard = BattlePokemon(charizard_data, charizard_data.hp)
        
        # Create test move
        thunderbolt = pokemon_data.get_move("thunderbolt")
        
        # Calculate damage
        damage = battle_simulator.calculate_damage(pikachu, charizard, thunderbolt)
        
        assert damage > 0
        assert isinstance(damage, int)
    
    def test_status_effect_application(self):
        """Test status effect application"""
        pikachu_data = pokemon_data.get_pokemon("pikachu")
        pikachu = BattlePokemon(pikachu_data, pikachu_data.hp)
        
        # Apply burn status
        message = battle_simulator.apply_status_effect(pikachu, "burn")
        assert "burn" in message.lower()
        assert pikachu.status == "burn"
        assert pikachu.status_turns > 0
        
        # Try to apply another status (should fail)
        message2 = battle_simulator.apply_status_effect(pikachu, "poison")
        assert "already affected" in message2.lower()
    
    def test_status_effect_processing(self):
        """Test status effect processing"""
        pikachu_data = pokemon_data.get_pokemon("pikachu")
        pikachu = BattlePokemon(pikachu_data, pikachu_data.hp)
        original_hp = pikachu.current_hp
        
        # Apply burn and process
        pikachu.status = "burn"
        pikachu.status_turns = 1
        
        messages = battle_simulator.process_status_effects(pikachu)
        
        assert len(messages) > 0
        assert "burn" in messages[0].lower()
        assert pikachu.current_hp < original_hp  # Should take damage
    
    def test_battle_simulation(self):
        """Test full battle simulation"""
        result = battle_simulator.simulate_battle("pikachu", "charizard")
        
        assert "winner" in result
        assert "total_turns" in result
        assert "final_hp" in result
        assert "battle_log" in result
        
        assert result["total_turns"] >= 1
        assert len(result["battle_log"]) > 0
        assert result["winner"] in ["Pikachu", "Charizard", "Draw (Turn limit reached)"]
    
    def test_battle_with_invalid_pokemon(self):
        """Test battle with invalid Pokemon"""
        result = battle_simulator.simulate_battle("pikachu", "mewtwo")
        
        assert "error" in result
        assert "available_pokemon" in result

class TestMCPServer:
    """Test MCP server functionality"""
    
    @pytest.mark.asyncio
    async def test_list_resources(self):
        """Test listing MCP resources"""
        resources = await server.list_resources()
        
        assert len(resources) >= 3
        resource_uris = [r.uri for r in resources]
        
        assert "pokemon://database/all" in resource_uris
        assert "pokemon://database/moves" in resource_uris
        assert "pokemon://types/effectiveness" in resource_uris
    
    @pytest.mark.asyncio
    async def test_read_pokemon_resource(self):
        """Test reading Pokemon database resource"""
        data = await server.read_resource("pokemon://database/all")
        
        # Should return valid JSON
        pokemon_list = json.loads(data)
        assert isinstance(pokemon_list, list)
        assert len(pokemon_list) >= 6
        
        # Check first Pokemon has required fields
        first_pokemon = pokemon_list[0]
        required_fields = ["name", "hp", "attack", "defense", "type1"]
        for field in required_fields:
            assert field in first_pokemon
    
    @pytest.mark.asyncio
    async def test_read_moves_resource(self):
        """Test reading moves database resource"""
        data = await server.read_resource("pokemon://database/moves")
        
        moves_dict = json.loads(data)
        assert isinstance(moves_dict, dict)
        assert len(moves_dict) > 0
        
        # Check a specific move
        assert "thunderbolt" in moves_dict
        thunderbolt = moves_dict["thunderbolt"]
        assert thunderbolt["type"] == "Electric"
        assert thunderbolt["power"] == 90
    
    @pytest.mark.asyncio
    async def test_list_tools(self):
        """Test listing MCP tools"""
        tools = await server.list_tools()
        
        assert len(tools) >= 3
        tool_names = [t.name for t in tools]
        
        assert "get_pokemon_info" in tool_names
        assert "battle_simulation" in tool_names
        assert "compare_pokemon" in tool_names
    
    @pytest.mark.asyncio
    async def test_get_pokemon_info_tool(self):
        """Test get_pokemon_info tool"""
        result = await server.call_tool("get_pokemon_info", {"name": "pikachu"})
        
        assert len(result) == 1
        assert result[0].type == "text"
        
        # Should return valid JSON
        info = json.loads(result[0].text)
        assert info["name"] == "Pikachu"
        assert "stats" in info
        assert "HP" in info["stats"]
    
    @pytest.mark.asyncio
    async def test_battle_simulation_tool(self):
        """Test battle_simulation tool"""
        result = await server.call_tool("battle_simulation", {
            "pokemon1": "pikachu",
            "pokemon2": "charizard"
        })
        
        assert len(result) == 1
        assert result[0].type == "text"
        
        # Should return valid battle result
        battle_result = json.loads(result[0].text)
        assert "winner" in battle_result
        assert "battle_log" in battle_result
        assert "total_turns" in battle_result
    
    @pytest.mark.asyncio
    async def test_compare_pokemon_tool(self):
        """Test compare_pokemon tool"""
        result = await server.call_tool("compare_pokemon", {
            "pokemon1": "pikachu",
            "pokemon2": "alakazam"
        })
        
        assert len(result) == 1
        assert result[0].type == "text"
        
        # Should return valid comparison
        comparison = json.loads(result[0].text)
        assert "pokemon1" in comparison
        assert "pokemon2" in comparison
        assert "stat_differences" in comparison

class TestEdgeCases:
    """Test edge cases and error handling"""
    
    def test_empty_pokemon_name(self):
        """Test empty Pokemon name"""
        pokemon = pokemon_data.get_pokemon("")
        assert pokemon is None
    
    def test_battle_with_same_pokemon(self):
        """Test battle with same Pokemon"""
        result = battle_simulator.simulate_battle("pikachu", "pikachu")
        
        assert "winner" in result
        assert result["total_turns"] >= 1
    
    def test_move_with_zero_power(self):
        """Test moves with zero power (status moves)"""
        pikachu_data = pokemon_data.get_pokemon("pikachu")
        charizard_data = pokemon_data.get_pokemon("charizard")
        
        pikachu = BattlePokemon(pikachu_data, pikachu_data.hp)
        charizard = BattlePokemon(charizard_data, charizard_data.hp)
        
        thunder_wave = pokemon_data.get_move("thunder_wave")
        damage = battle_simulator.calculate_damage(pikachu, charizard, thunder_wave)
        
        assert damage == 0  # Status moves should do no damage

if __name__ == "__main__":
    pytest.main([__file__, "-v"])