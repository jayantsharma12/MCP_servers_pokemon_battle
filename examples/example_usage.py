#!/usr/bin/env python3
"""
Example usage of Pokemon MCP Server
This file shows how to use the Pokemon server functionality
"""

import sys
import os
import asyncio
import json

# Add parent directory to path to import pokemon_server
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from pokemon_server import pokemon_data, battle_simulator, server

async def example_basic_pokemon_info():
    """Example: Get basic Pokemon information"""
    print("=== Basic Pokemon Information ===")
    
    # Get Pikachu info
    pikachu = pokemon_data.get_pokemon("pikachu")
    if pikachu:
        print(f"Pokemon: {pikachu.name}")
        print(f"Type: {pikachu.type1}" + (f"/{pikachu.type2}" if pikachu.type2 else ""))
        print(f"HP: {pikachu.hp}")
        print(f"Attack: {pikachu.attack}")
        print(f"Defense: {pikachu.defense}")
        print(f"Speed: {pikachu.speed}")
        print(f"Abilities: {', '.join(pikachu.abilities)}")
        print(f"Moves: {', '.join(pikachu.moves)}")
        print(f"Evolution: {pikachu.evolution_info}")
    
    print("\n" + "="*50 + "\n")

async def example_mcp_tools():
    """Example: Using MCP tools directly"""
    print("=== MCP Tools Example ===")
    
    # Example 1: Get Pokemon info tool
    print("1. Getting Pokemon Info via MCP Tool:")
    result = await server.call_tool("get_pokemon_info", {"name": "gengar"})
    info = json.loads(result[0].text)
    print(json.dumps(info, indent=2))
    
    print("\n2. Comparing Pokemon via MCP Tool:")
    result = await server.call_tool("compare_pokemon", {
        "pokemon1": "alakazam",
        "pokemon2": "gengar"
    })
    comparison = json.loads(result[0].text)
    
    print(f"Alakazam vs Gengar Comparison:")
    print(f"Speed difference: {comparison['stat_differences']['Speed']}")
    print(f"Sp. Attack difference: {comparison['stat_differences']['Sp. Attack']}")
    
    print("\n3. Battle Simulation via MCP Tool:")
    result = await server.call_tool("battle_simulation", {
        "pokemon1": "alakazam",
        "pokemon2": "gengar"
    })
    battle = json.loads(result[0].text)
    print(f"Winner: {battle['winner']}")
    print(f"Turns: {battle['total_turns']}")
    
    print("\n" + "="*50 + "\n")

async def example_mcp_resources():
    """Example: Reading MCP resources"""
    print("=== MCP Resources Example ===")
    
    # Example 1: Read all Pokemon data
    print("1. Reading Pokemon Database:")
    pokemon_data_str = await server.read_resource("pokemon://database/all")
    pokemon_list = json.loads(pokemon_data_str)
    print(f"Total Pokemon in database: {len(pokemon_list)}")
    
    # Show first Pokemon
    first_pokemon = pokemon_list[0]
    print(f"First Pokemon: {first_pokemon['name']}")
    print(f"Stats: HP={first_pokemon['hp']}, ATK={first_pokemon['attack']}")
    
    print("\n2. Reading Moves Database:")
    moves_data_str = await server.read_resource("pokemon://database/moves")
    moves_dict = json.loads(moves_data_str)
    print(f"Total Moves in database: {len(moves_dict)}")
    
    # Show a powerful move
    if "fire_blast" in moves_dict:
        fire_blast = moves_dict["fire_blast"]
        print(f"Fire Blast: {fire_blast['power']} power, {fire_blast['accuracy']}% accuracy")
    
    print("\n3. Reading Type Effectiveness:")
    effectiveness_str = await server.read_resource("pokemon://types/effectiveness")
    effectiveness_dict = json.loads(effectiveness_str)
    print(f"Type effectiveness chart loaded with {len(effectiveness_dict)} types")
    
    if "Fire" in effectiveness_dict:
        fire_effectiveness = effectiveness_dict["Fire"]
        print(f"Fire type effectiveness: {len(fire_effectiveness)} type interactions")
    
    print("\n" + "="*50 + "\n")

async def example_status_effects():
    """Example: Status effects in battle"""
    print("=== Status Effects Example ===")
    
    # Create battle Pokemon for testing
    from pokemon_server import BattlePokemon
    
    pikachu_data = pokemon_data.get_pokemon("pikachu")
    pikachu = BattlePokemon(pikachu_data, pikachu_data.hp)
    
    print(f"Testing status effects on {pikachu.pokemon.name}")
    print(f"Initial HP: {pikachu.current_hp}/{pikachu.pokemon.hp}")
    
    # Test burn
    print("\n1. Applying Burn:")
    burn_msg = battle_simulator.apply_status_effect(pikachu, "burn")
    print(f"  {burn_msg}")
    
    # Process burn for a few turns
    for turn in range(1, 4):
        print(f"\n  Turn {turn}:")
        status_msgs = battle_simulator.process_status_effects(pikachu)
        for msg in status_msgs:
            print(f"    {msg}")
        print(f"    HP now: {pikachu.current_hp}/{pikachu.pokemon.hp}")
    
    print("\n" + "="*50 + "\n")

async def example_ai_integration():
    """Example: How to integrate with AI APIs (conceptual)"""
    print("=== AI Integration Example (Conceptual) ===")
    
    print("This example shows how you could integrate AI APIs:")
    print()
    
    # Mock AI integration example
    print("1. OpenAI Integration:")
    print("   # import openai")
    print("   # client = openai.OpenAI(api_key='your-key')")
    print("   # response = client.chat.completions.create(")
    print("   #     model='gpt-4',")
    print("   #     messages=[{'role': 'user', 'content': f'Analyze this Pokemon battle: {battle_result}'}]")
    print("   # )")
    
    print("\n2. Anthropic Integration:")
    print("   # import anthropic")
    print("   # client = anthropic.Anthropic(api_key='your-key')")
    print("   # response = client.messages.create(")
    print("   #     model='claude-3-sonnet-20240229',")
    print("   #     messages=[{'role': 'user', 'content': f'Suggest battle strategy for {pokemon.name}'}]")
    print("   # )")
    
    print("\n3. Google Gemini Integration:")
    print("   # import google.generativeai as genai")
    print("   # genai.configure(api_key='your-key')")
    print("   # model = genai.GenerativeModel('gemini-pro')")
    print("   # response = model.generate_content(f'Create Pokemon team with {pokemon_names}')")
    
    print("\nThese integrations could provide:")
    print("- Battle strategy recommendations")
    print("- Team composition suggestions")
    print("- Move effectiveness analysis")
    print("- Pokemon lore and descriptions")
    
    print("\n" + "="*50 + "\n")

async def example_performance_test():
    """Example: Performance testing"""
    print("=== Performance Test ===")
    
    import time
    
    # Test multiple battles for performance
    start_time = time.time()
    battle_count = 10
    
    print(f"Running {battle_count} battles for performance testing...")
    
    results = []
    for i in range(battle_count):
        result = battle_simulator.simulate_battle("pikachu", "charizard")
        results.append(result)
    
    end_time = time.time()
    total_time = end_time - start_time
    
    print(f"Completed {battle_count} battles in {total_time:.2f} seconds")
    print(f"Average time per battle: {total_time/battle_count:.3f} seconds")
    
    # Analyze results
    winners = {}
    total_turns = 0
    
    for result in results:
        winner = result['winner']
        winners[winner] = winners.get(winner, 0) + 1
        total_turns += result['total_turns']
    
    print(f"Average turns per battle: {total_turns/battle_count:.1f}")
    print("Win distribution:")
    for winner, count in winners.items():
        percentage = (count / battle_count) * 100
        print(f"  {winner}: {count}/{battle_count} ({percentage:.1f}%)")
    
    print("\n" + "="*50 + "\n")

async def main():
    """Run all examples"""
    print("Pokemon MCP Server - Example Usage")
    print("=" * 60)
    print()
    
    try:
        # Basic examples
        await example_basic_pokemon_info()
        await example_all_pokemon()
        await example_type_effectiveness()
        await example_move_info()
        
        # Battle examples
        await example_simple_battle()
        await example_multiple_battles()
        await example_status_effects()
        
        # MCP examples
        await example_mcp_tools()
        await example_mcp_resources()
        
        # Advanced examples
        await example_ai_integration()
        await example_performance_test()
        
        print("All examples completed successfully! ✅")
        
    except Exception as e:
        print(f"Error running examples: {e}")
        import traceback
        traceback.print_exc()

async def example_all_pokemon():
    """Example: List all available Pokemon"""
    print("=== All Available Pokemon ===")
    
    all_pokemon = pokemon_data.get_all_pokemon()
    for i, pokemon in enumerate(all_pokemon, 1):
        types = pokemon.type1 + (f"/{pokemon.type2}" if pokemon.type2 else "")
        print(f"{i}. {pokemon.name} ({types}) - HP: {pokemon.hp}")
    
    print(f"\nTotal Pokemon: {len(all_pokemon)}")
    print("\n" + "="*50 + "\n")

async def example_type_effectiveness():
    """Example: Check type effectiveness"""
    print("=== Type Effectiveness Examples ===")
    
    examples = [
        ("Water", "Fire"),
        ("Electric", "Water"), 
        ("Electric", "Ground"),
        ("Fire", "Grass"),
        ("Psychic", "Fighting"),
        ("Ghost", "Normal")
    ]
    
    for attack_type, defend_type in examples:
        effectiveness = pokemon_data.get_type_effectiveness(attack_type, defend_type)
        
        if effectiveness == 2.0:
            effect_text = "Super Effective!"
        elif effectiveness == 0.5:
            effect_text = "Not very effective..."
        elif effectiveness == 0.0:
            effect_text = "No effect!"
        else:
            effect_text = "Normal effectiveness"
        
        print(f"{attack_type} vs {defend_type}: {effectiveness}x ({effect_text})")
    
    print("\n" + "="*50 + "\n")

async def example_move_info():
    """Example: Get move information"""
    print("=== Move Information ===")
    
    moves_to_check = ["thunderbolt", "flamethrower", "hydro_pump", "solar_beam"]
    
    for move_name in moves_to_check:
        move = pokemon_data.get_move(move_name)
        if move:
            print(f"Move: {move.name}")
            print(f"  Type: {move.type}")
            print(f"  Power: {move.power}")
            print(f"  Accuracy: {move.accuracy}%")
            print(f"  PP: {move.pp}")
            if move.status_effect:
                print(f"  Status Effect: {move.status_effect}")
            if move.effect:
                print(f"  Special Effect: {move.effect}")
            print()
    
    print("="*50 + "\n")

async def example_simple_battle():
    """Example: Simple battle simulation"""
    print("=== Simple Battle Simulation ===")
    
    print("Battle: Pikachu vs Charizard")
    print("-" * 30)
    
    result = battle_simulator.simulate_battle("pikachu", "charizard")
    
    print(f"Winner: {result['winner']}")
    print(f"Total Turns: {result['total_turns']}")
    print(f"Final HP: {result['final_hp']}")
    
    print("\nBattle Log (last 10 messages):")
    for log_entry in result['battle_log'][-10:]:
        print(f"  {log_entry}")
    
    print("\n" + "="*50 + "\n")

async def example_multiple_battles():
    """Example: Multiple battle simulations"""
    print("=== Multiple Battle Tournament ===")
    
    pokemon_list = ["pikachu", "charizard", "blastoise", "venusaur"]
    results = {}
    
    # Run battles between all pairs
    for i in range(len(pokemon_list)):
        for j in range(i + 1, len(pokemon_list)):
            pokemon1 = pokemon_list[i]
            pokemon2 = pokemon_list[j]
            
            print(f"Battle: {pokemon1.title()} vs {pokemon2.title()}")
            
            result = battle_simulator.simulate_battle(pokemon1, pokemon2)
            winner = result['winner']
            turns = result['total_turns']
            
            battle_key = f"{pokemon1}_vs_{pokemon2}"
            results[battle_key] = {
                'winner': winner,
                'turns': turns,
                'pokemon1': pokemon1,
                'pokemon2': pokemon2
            }
            
            print(f"  Winner: {winner} in {turns} turns")
            print()
    
    # Summary
    print("Tournament Results Summary:")
    wins = {}
    for battle_result in results.values():
        winner = battle_result['winner']
        if winner not in ["Draw (Turn limit reached)"]:
            wins[winner.lower()] = wins.get(winner.lower(), 0) + 1
    
    print("Win counts:")
    for pokemon, win_count in sorted(wins.items(), key=lambda x: x[1], reverse=True):
        print(f"  {pokemon.title()}: {win_count} wins")
    
    print("\n" + "="*50 + "\n")