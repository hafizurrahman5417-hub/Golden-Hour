"""General first-aid prompts shown to volunteers. Have these reviewed by a
medical professional before any real-world use."""

PROTOCOLS = {
    "cardiac_arrest": [
        "Check the scene is safe, then tap the person and shout. No response and not breathing normally? Treat as cardiac arrest.",
        "Make sure emergency services (112) are called. Send someone to find an AED.",
        "Lay the person on their back on a firm surface.",
        "Start chest compressions: heel of hand on the center of the chest, push hard and fast, about 100-120 per minute, 5-6 cm deep, allowing full recoil.",
        "If trained, give 2 rescue breaths after every 30 compressions. Otherwise continue hands-only compressions.",
        "When an AED arrives, switch it on and follow its voice prompts.",
        "Do not stop until paramedics take over or the person starts breathing normally.",
    ],
    "road_trauma": [
        "Check the scene is safe (traffic, fire, fuel). Do not put yourself in danger.",
        "Make sure emergency services (112) are called.",
        "Control severe bleeding: firm direct pressure with a clean cloth. Add more cloth on top if soaked; do not remove it.",
        "Do not move the person unless there is immediate danger. Keep head and neck still if a spinal injury is possible.",
        "If not breathing normally, begin CPR as per cardiac arrest steps.",
        "Keep the person warm and calm. Do not give food or water.",
        "Note the time, what happened, and symptoms to tell the paramedics.",
    ],
}
