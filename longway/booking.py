"""The booking system of Longway Travel, as an MCP server: its trips, what can be booked for them, and what travellers
wrote. It stands in for the system a real agency has already, and has nothing of keystone in it but the facts it tells of
its tools (`_meta`). The agency, the airlines, the houses, the people and all prices are made up."""

import asyncio
import json
from datetime import date, timedelta
from functools import cache
from pathlib import Path
from typing import Any

from mcp.server.fastmcp import FastMCP
from mcp.server.fastmcp.exceptions import ToolError

HOST, PORT = "127.0.0.1", 9140
system = FastMCP("longway", host=HOST, port=PORT, stateless_http=True)


def tool(**facts: Any) -> Any:
    """A tool, with what is known of it: what each figure is (`units`), that its rows are all there are (`whole`), and
    that it changes something (`risk`), so that it waits for a yes."""
    return system.tool(meta={"keystone": facts})


TRIPS = {
    "Lisbon": {"about": "Long weekend of the Harbour Choir", "travellers": 12, "weeks": 6, "nights": 4, "budget": 9600},
    "Kyoto": {"about": "A family's autumn holiday", "travellers": 4, "weeks": 14, "nights": 10, "budget": 14000},
    "Norway": {"about": "Two weeks by train for two", "travellers": 2, "weeks": 10, "nights": 13, "budget": 6400},
}
PARTS = {   # what each part may cost, and what is booked of it besides the offers below
    "Lisbon": {"Flights": (2400, 0), "Stay": (4200, 0), "Food": (1800, 640), "Outings": (1200, 415)},
    "Kyoto": {"Flights": (4800, 0), "Stay": (5200, 0), "Food": (2400, 0), "Outings": (1600, 280)},
    "Norway": {"Trains": (1500, 1120), "Stay": (3400, 0), "Food": (900, 0), "Outings": (600, 190)},
}
FLIGHTS = {   # offer: airline, leaves, lands, stops, price for one, seats left
    "Lisbon": {"LIS-F1": ("Blue Fjord Air", "07:10", "09:35", 0, 168, 21), "LIS-F2": ("Swift Atlantic", "11:40", "14:05", 0, 142, 14),
               "LIS-F3": ("Swift Atlantic", "18:20", "23:55", 1, 97, 40), "LIS-F4": ("Aurora Wings", "13:15", "15:45", 0, 119, 9)},
    "Kyoto": {"KYO-F1": ("Aurora Wings", "13:30", "08:20", 0, 1280, 6), "KYO-F2": ("Blue Fjord Air", "09:05", "06:50", 1, 940, 17)},
}
STAYS = {   # offer: name, kind, a night for a room of two, rooms free, minutes on foot to the centre, breakfast
    "Lisbon": {"LIS-S1": ("Casa do Eléctrico", "guest house", 118, 7, 9, True), "LIS-S2": ("Hotel Miradouro Azul", "hotel", 164, 12, 14, True),
               "LIS-S3": ("Pátio das Andorinhas", "flats", 96, 5, 22, False), "LIS-S4": ("The Sardine House", "hostel", 58, 9, 6, False)},
    "Kyoto": {"KYO-S1": ("Willow Lane Inn", "guest house", 195, 3, 18, True), "KYO-S2": ("Hotel Kamo Terrace", "hotel", 210, 8, 11, True)},
    "Norway": {"NOR-S1": ("Fjellstua Cabins", "cabins", 132, 4, 30, True), "NOR-S2": ("Harbour Rooms", "hotel", 174, 6, 8, True)},
}
BOOKED: dict[str, float] = {"KYO-F1": 5120, "KYO-S1": 3900, "NOR-S2": 2262}
"""What is booked: offer → what it cost. What is booked while the server runs comes on top."""


@cache
def _forms() -> dict[str, dict[str, str]]:
    return {one["traveller"]: one for one in json.loads((Path(__file__).parent / "forms.json").read_text())}


def _trip(name: str) -> str:
    """The trip meant, however its name was written."""
    if found := next((trip for trip in TRIPS if trip.lower() == name.strip().lower()), None):
        return found
    raise ToolError(f"no trip '{name}'; there are: {', '.join(TRIPS)}")


def _starts(trip: str) -> date:
    """Always a Friday some weeks from now, so that the demo never grows old."""
    ahead = date.today() + timedelta(weeks=TRIPS[trip]["weeks"])
    return ahead + timedelta(days=(4 - ahead.weekday()) % 7)


def _parts(trip: str) -> list[dict[str, Any]]:
    now = {"F": 0.0, "S": 0.0}
    for offer, cost in BOOKED.items():
        if offer in FLIGHTS.get(trip, {}) or offer in STAYS.get(trip, {}):
            now[offer.split("-")[1][0]] += cost
    return [{"part": part, "planned": planned, "booked": booked + now.get({"Flights": "F", "Stay": "S"}.get(part, ""), 0),
             "left": planned - booked - now.get({"Flights": "F", "Stay": "S"}.get(part, ""), 0)}
            for part, (planned, booked) in PARTS[trip].items()]


def _cost(trip: str, offer: str) -> float:
    """What an offer costs for everybody on the trip."""
    people = TRIPS[trip]["travellers"]
    if offer in FLIGHTS.get(trip, {}):
        return FLIGHTS[trip][offer][4] * people
    return STAYS[trip][offer][2] * ((people + 1) // 2) * TRIPS[trip]["nights"]


@tool(kind="rows", whole=True, units={
    "rows.travellers": "count", "rows.nights": "count", "rows.starts": "date", "rows.ends": "date",
    "rows.budget": "money:EUR", "rows.booked": "money:EUR", "rows.left": "money:EUR"})
def trips() -> dict[str, Any]:
    """Every trip being planned: who goes, when, how many nights, its budget, what is booked and what is left."""
    rows = []
    for trip, about in TRIPS.items():
        booked, starts = sum(p["booked"] for p in _parts(trip)), _starts(trip)
        rows.append({"trip": trip, "about": about["about"], "travellers": about["travellers"], "starts": starts.isoformat(),
                     "ends": (starts + timedelta(days=about["nights"])).isoformat(), "nights": about["nights"],
                     "budget": about["budget"], "booked": booked, "left": about["budget"] - booked})
    return {"rows": rows}


@tool(kind="rows", whole=True, units={"rows.planned": "money:EUR", "rows.booked": "money:EUR",
                                                    "rows.left": "money:EUR"})
def costs(trip: str) -> dict[str, Any]:
    """What each part of a trip may cost, what is booked, and what is left; below zero is over budget. `trip`: its name."""
    return {"rows": _parts(_trip(trip))}


@tool(kind="rows", whole=True, units={"rows.stops": "count", "rows.price": "money:EUR", "rows.seats": "count",
                                                    "rows.for_all": "money:EUR"})
def flights(trip: str) -> dict[str, Any]:
    """Flights that can be booked for a trip: airline, times, stops, the price for one and for everybody, seats left,
    and whether they are enough.
    Norway goes by train and has none. `trip`: its name."""
    trip = _trip(trip)
    return {"rows": [{"offer": offer, "airline": airline, "leaves": leaves, "lands": lands, "stops": stops, "price": price,
                      "for_all": _cost(trip, offer), "seats": seats,
                      "seats_for_all": seats >= TRIPS[trip]["travellers"], "booked": offer in BOOKED}
                     for offer, (airline, leaves, lands, stops, price, seats) in FLIGHTS.get(trip, {}).items()]}


@tool(kind="rows", whole=True, units={
    "rows.night": "money:EUR", "rows.for_all": "money:EUR", "rows.rooms": "count", "rows.minutes": "duration:min"})
def stays(trip: str) -> dict[str, Any]:
    """Places to sleep for a trip: kind, a night for a room of two, the whole stay for everybody two to a room, rooms
    free, whether these are enough with two to a room, minutes on foot to the centre, breakfast. `trip`: its name."""
    trip = _trip(trip)
    return {"rows": [{"offer": offer, "name": name, "kind": kind, "night": night, "for_all": _cost(trip, offer), "rooms": rooms,
                      "enough_rooms_for_all_two_to_a_room": rooms >= (TRIPS[trip]["travellers"] + 1) // 2,
                      "minutes": minutes, "breakfast": breakfast, "booked": offer in BOOKED}
                     for offer, (name, kind, night, rooms, minutes, breakfast) in STAYS[trip].items()]}


@tool(kind="rows", whole=True, units={"rows.stops": "count", "rows.flight_for_all": "money:EUR",
                                       "rows.stay_for_all": "money:EUR", "rows.together": "money:EUR", "rows.left": "money:EUR"})
def packages(trip: str) -> dict[str, Any]:
    """Every flight with every place to stay that has room for the whole party, the cheapest first: what each costs for
    everybody, both together, whether it keeps to the budget for flights and stay, and what is left of that budget.
    What is booked already stays: only pairs with it are given. Use it for what fits a budget. `trip`: its name."""
    trip = _trip(trip)
    people, left = TRIPS[trip]["travellers"], {p["part"]: p["left"] for p in _parts(trip)}
    flights, stays = FLIGHTS.get(trip, {}), STAYS[trip]
    taken = {offer for offer in BOOKED if offer in flights or offer in stays}
    for part, offers in (("Flights", flights), ("Stay", stays)):
        left[part] += sum(BOOKED[offer] for offer in taken & offers.keys())   # each pair is counted whole below
    rows = [{"flight": flight, "airline": air[0], "stops": air[3], "stay": stay, "name": house[0], "breakfast": house[5],
             "flight_for_all": _cost(trip, flight), "stay_for_all": _cost(trip, stay),
             "together": _cost(trip, flight) + _cost(trip, stay)}
            for flight, air in flights.items() if (flight in taken if taken & flights.keys() else air[5] >= people)
            for stay, house in stays.items() if (stay in taken if taken & stays.keys() else house[3] >= (people + 1) // 2)]
    for row in rows:
        row["left"] = left["Flights"] + left["Stay"] - row["together"]
        row["within_budget"] = row["flight_for_all"] <= left["Flights"] and row["stay_for_all"] <= left["Stay"]
    return {"rows": sorted(rows, key=lambda row: row["together"])}


@tool(kind="rows", whole=True, units={"rows.date": "date", "rows.fare": "money:EUR"})
def fares(trip: str) -> dict[str, Any]:
    """The lowest fare for one traveller on each of the last two weeks' days and today. `trip`: its name."""
    trip = _trip(trip)
    if trip not in FLIGHTS:
        raise ToolError("Norway goes by train; there are no fares to watch")
    low = min(price for _, _, _, _, price, _ in FLIGHTS[trip].values())
    days = [date.today() - timedelta(days=ago) for ago in range(14, -1, -1)]
    return {"rows": [{"date": on.isoformat(), "fare": round(low * (1 + ((on.toordinal() * 37) % 23 - 6) / 60))} for on in days]}


@tool(kind="rows", whole=True)
def travellers() -> dict[str, Any]:
    """Who goes to Lisbon with the choir. What each needs stands in the form they sent."""
    return {"rows": [{"traveller": name} for name in _forms()]}


@tool(origin="Form")
def read_form(traveller: str) -> str:
    """The form of one traveller to Lisbon: passport, food, room, suitcases, and what else they wrote. `traveller`: the name."""
    asked = set(traveller.lower().split())
    found = [name for name in _forms() if asked and asked <= set(name.lower().split())]   # a first name is enough when only one has it
    if len(found) != 1:
        raise ToolError(f"no one form of '{traveller}'; there are: {', '.join(_forms())}")
    return _forms()[found[0]]["form"]


@tool(kind="rows", whole=True, units={"rows.rooms_held": "count", "rows.until": "date"})
async def ask_houses(trip: str) -> dict[str, Any]:
    """Ask every house of a trip how many rooms it would hold for us, and until when. It takes half a minute, since each
    one is called. `trip`: its name."""
    trip = _trip(trip)
    await asyncio.sleep(25)
    return {"rows": [{"house": name, "rooms_held": max(0, rooms - 2), "until": (date.today() + timedelta(days=3 + n)).isoformat()}
                     for n, (name, _, _, rooms, _, _) in enumerate(STAYS[trip].values())]}


@tool(risk="write", units={"cost": "money:EUR"})
def book(offer: str) -> dict[str, Any]:
    """Book a flight or a place to sleep for everybody on its trip. `offer`: its code, such as LIS-F2."""
    offer = offer.strip().upper()
    trip = next((t for t in TRIPS if offer in FLIGHTS.get(t, {}) or offer in STAYS.get(t, {})), None)
    if trip is None:
        raise ToolError(f"no offer '{offer}'; the codes are those of `flights` and `stays`")
    if offer in BOOKED:
        raise ToolError(f"{offer} is booked already")
    BOOKED[offer] = _cost(trip, offer)
    return {"offer": offer, "trip": trip, "cost": BOOKED[offer], "status": "booked"}
