"""Structured English Vedic astrology report texts matching the sample PDF sections (deterministic, non-LLM)."""

LAGNA_REPORTS: dict[str, dict[str, str]] = {
    "Aries": {
        "health": "Aries Lagna gives strong vitality, heat, and active energy. Watch for headaches, stress, inflammation, or minor accidents when rushing. Regular exercise and cooling habits help maintain balance.",
        "personality": "Courageous, direct, independent, and action-oriented. You prefer leading initiatives rather than waiting on others, though impatience can occasionally cause friction.",
        "appearance": "Medium to athletic build, sharp expressive eyes, energetic walk, and youthful vigor.",
    },
    "Taurus": {
        "health": "Generally steady constitution with good endurance. Pay attention to throat, neck, thyroid, and rich-food digestion.",
        "personality": "Calm, dependable, practical, and appreciative of art, comfort, and stability. Loyal in relationships, though can be firm and unyielding once decided.",
        "appearance": "Well-proportioned build, pleasant face, steady gaze, and composed bearing.",
    },
    "Gemini": {
        "health": "Active nervous system; watch for respiratory sensitivity, shoulders/arms fatigue, or mental restlessness when overworking.",
        "personality": "Curious, articulate, quick-witted, and adaptable. Thrives in communication, commerce, analysis, and multi-tasking environments.",
        "appearance": "Youthful look, expressive hands and eyes, brisk movement, and alert posture.",
    },
    "Cancer": {
        "health": "Cancer Lagna makes digestion, chest/phlegm, stomach sensitivity, and emotional stress key areas to care for. Mindful eating and calm routines support lasting wellness.",
        "personality": "Intuitive, empathetic, protective, and deeply attached to home and family. Strong memory and devotion make you loyal, though emotional sensitivity requires balance.",
        "appearance": "Soft or rounded facial features, expressive eyes, fair-to-medium complexion, and caring demeanor.",
    },
    "Leo": {
        "health": "Strong heart and core vitality; manage heat, acidity, blood pressure, and spine/back posture.",
        "personality": "Dignified, generous, confident, and natural leader. Values honor, creativity, and self-respect.",
        "appearance": "Commanding presence, broad shoulders, expressive eyes, and upright posture.",
    },
    "Virgo": {
        "health": "Sensitive digestion and nerves; structured routines, clean diet, and sleep hygiene keep energy steady.",
        "personality": "Analytical, methodical, detail-oriented, and service-minded. Excels at solving practical problems and organizing complex work.",
        "appearance": "Neat, youthful appearance, observant eyes, and refined bearing.",
    },
    "Libra": {
        "health": "Generally balanced; take care of kidneys, lower back, and hydration.",
        "personality": "Diplomatic, fair-minded, socially graceful, and aesthetically inclined. Seeks harmony and partnership in personal and professional life.",
        "appearance": "Well-balanced features, charming smile, and poised manner.",
    },
    "Scorpio": {
        "health": "High stamina and resilience; avoid holding emotional tension, and monitor digestive heat and blood pressure.",
        "personality": "Determined, perceptive, private, and resourceful. Capable of deep research, transformation, and unwavering focus.",
        "appearance": "Intense penetrating eyes, strong physique, and composed self-control.",
    },
    "Sagittarius": {
        "health": "Good natural resilience and optimism; care for hips, thighs, liver, and physical overexertion.",
        "personality": "Philosophical, honest, adventurous, and principled. Drawn to higher learning, teaching, travel, and dharmic values.",
        "appearance": "Tall or well-built frame, bright expression, and open friendly demeanor.",
    },
    "Capricorn": {
        "health": "Enduring stamina that improves with age; care for knees, joints, bones, and fatigue from overwork.",
        "personality": "Disciplined, patient, ambitious, and pragmatic. Achieves lasting success through steady effort and responsibility.",
        "appearance": "Structured bone frame, serious thoughtful expression, and mature composure.",
    },
    "Aquarius": {
        "health": "Watch circulation, ankles/calves, and nervous tension; regular walking and relaxation help.",
        "personality": "Humanitarian, original, independent, and forward-thinking. Values intellectual freedom and collective progress.",
        "appearance": "Distinctive features, thoughtful eyes, and calm, unconventional poise.",
    },
    "Pisces": {
        "health": "Sensitive constitution; care for feet, lymphatic balance, sleep, and emotional serenity.",
        "personality": "Compassionate, imaginative, spiritual, and gentle. Drawn to wisdom, healing, music, and selfless service.",
        "appearance": "Soft expressive eyes, calm face, and approachable warmth.",
    },
}

NAKSHATRA_PROFILES: dict[str, tuple[str, str, str]] = {
    "Ashwini": ("Swift, pioneering, energetic, and healing-minded.", "Medicine, transport, emergency services, sports, or entrepreneurship.", "Warm and protective toward family, though restless when constrained."),
    "Bharani": ("Determined, creative, disciplined, and transformative.", "Law, management, arts, healthcare, or hospitality.", "Deeply committed to duties and family stability."),
    "Krittika": ("Sharp intellect, principled, courageous, and direct.", "Administration, defense, culinary arts, auditing, or teaching.", "Protective and proud of family traditions."),
    "Rohini": ("Artistic, charming, steady, and prosperous.", "Agriculture, design, fashion, finance, music, or real estate.", "Affectionate, family-centered, and appreciative of domestic harmony."),
    "Mrigashira": ("Curious, gentle, perceptive, and always seeking knowledge.", "Research, writing, travel, textiles, or technology.", "Friendly and communicative, valuing intellectual companionship."),
    "Ardra": ("Intense, analytical, compassionate after overcoming storms.", "Engineering, data science, medicine, psychology, or research.", "Learns patience and empathy through life's turning points."),
    "Punarvasu": ("Optimistic, generous, philosophical, and resilient.", "Teaching, counseling, publishing, hospitality, or spirituality.", "Nurturing and forgiving, bringing renewal to family bonds."),
    "Pushya": ("Nourishing, ethical, spiritual, and respected.", "Education, advisory roles, governance, charity, or dairy/food.", "Devoted to elders, children, and dharmic household values."),
    "Ashlesha": ("Insightful, strategic, observant, and deeply intuitive.", "Psychology, law, occult/research, chemistry, or finance.", "Protective of close circles; benefits from open communication."),
    "Magha": ("Dignified, traditional, authoritative, and proud.", "Leadership, government, heritage, management, or judiciary.", "Honors ancestors and maintains family prestige."),
    "Purva Phalguni": ("Warm-hearted, creative, joyful, and generous.", "Entertainment, media, design, hospitality, or public relations.", "Enjoys festive gatherings and affectionate relationships."),
    "Uttara Phalguni": ("Sincere, reliable, helpful, and fair-minded.", "Banking, administration, teaching, philanthropy, or human resources.", "Supportive spouse and steady provider, attentive to family wellbeing."),
    "Hasta": ("Skillful, clever, practical, and detail-oriented.", "Crafts, surgery, accounting, IT, commerce, or writing.", "Helpful, organized, and attentive to daily household care."),
    "Chitra": ("Artistic, visionary, charismatic, and precise.", "Architecture, design, jewelry, engineering, or media.", "Values beauty and harmony; learns patience in close ties."),
    "Swati": ("Independent, diplomatic, flexible, and enterprising.", "Trade, aviation, law, diplomacy, or independent consulting.", "Polite and peace-loving, needing space alongside commitment."),
    "Vishakha": ("Ambitious, focused, persuasive, and goal-driven.", "Politics, law, leadership, science, or large enterprises.", "Devoted once committed; achieves steady growth after early effort."),
    "Anuradha": ("Loyal, disciplined, cooperative, and spiritually inclined.", "International business, research, diplomacy, or healing.", "Cherishes lifelong friendships and devoted family ties."),
    "Jyeshtha": ("Responsible, sharp, protective, and senior-minded.", "Defense, management, investigation, surgery, or strategy.", "Takes early family responsibility and guards loved ones."),
    "Mula": ("Truth-seeking, philosophical, investigative, and fearless.", "Research, medicine, philosophy, astrology, or root-cause analysis.", "Direct in speech; finds deep peace through spiritual grounding."),
    "Purva Ashadha": ("Confident, persuasive, principled, and resilient.", "Law, public speaking, water/maritime, education, or arts.", "Loyal and optimistic, inspiring confidence in family."),
    "Uttara Ashadha": ("Sincere, soft-spoken, principled, ethical, and persistent. Values dignity over ostentation and rises steadily through hard work.", "Teaching, banking, law, public administration, counseling, advisory, or disciplined enterprise.", "Devoted and responsible partner; family life is harmonious with ongoing care for loved ones' health."),
    "Shravana": ("Attentive listener, learned, cultured, and composed.", "Education, media, counseling, linguistics, or administration.", "Respectful toward elders and supportive in family decisions."),
    "Dhanishta": ("Rhythmic, resourceful, ambitious, and charitable.", "Music, real estate, finance, surgery, or team leadership.", "Values harmony; flourishes through collaboration and patience."),
    "Shatabhisha": ("Independent, philosophical, scientific, and healing-oriented.", "Medicine, astronomy, technology, research, or alternative healing.", "Private by nature yet deeply committed to truth and service."),
    "Purva Bhadrapada": ("Idealistic, intense, visionary, and transformative.", "Teaching, writing, research, philosophy, or social reform.", "Deeply loyal with strong convictions and spiritual depth."),
    "Uttara Bhadrapada": ("Wise, calm, charitable, and enduring.", "Counseling, finance, spirituality, architecture, or social service.", "Peaceful domestic life built on patience and compassion."),
    "Revati": ("Compassionate, gentle, imaginative, and protective.", "Arts, travel, counseling, hospitality, or animal welfare.", "Kind-hearted and supportive, fostering a nurturing home."),
}

PLANET_DIGNITY_NOTE = {
    "Sun": "vitality, authority, father, soul purpose, and leadership",
    "Moon": "mind, emotions, mother, intuition, and public goodwill",
    "Mars": "courage, initiative, siblings, land, and technical drive",
    "Mercury": "intellect, speech, commerce, writing, and analytical skill",
    "Jupiter": "wisdom, dharma, children, teachers, and expansion",
    "Venus": "harmony, arts, marriage, comforts, and refinement",
    "Saturn": "discipline, endurance, service, justice, and longevity",
    "Rahu": "ambition, foreign connections, innovation, and unconventional paths",
    "Ketu": "detachment, spiritual insight, research, and inner wisdom",
}

HOUSE_THEME = {
    1: "self, health, and personal direction",
    2: "wealth, speech, and family values",
    3: "courage, siblings, and communication",
    4: "home, mother, property, and peace of mind",
    5: "education, creativity, and progeny",
    6: "service, competition, and daily discipline",
    7: "marriage, partnerships, and public dealings",
    8: "longevity, research, and sudden transformation",
    9: "fortune, dharma, higher learning, and long journeys",
    10: "career, status, and public responsibility",
    11: "gains, social networks, and fulfillment of goals",
    12: "expenses, foreign travel, rest, and spiritual liberation",
}

DASHA_EFFECT_TEMPLATE = (
    "During {lord} Mahadasha ({start} to {end}), {lord} is placed in {sign} in House {house} "
    "from the Ascendant ({theme}). This period highlights matters of {signif}, rewarding steady effort, "
    "disciplined planning, and balanced conduct."
)

GOCHAR_NOTE_BY_HOUSE = {
    1: "Personal energy, health awareness, and new initiatives take priority; pace decisions calmly.",
    2: "Focus on family communication, savings, and mindful speech.",
    3: "Favourable for courage, short journeys, networking, and skill-building.",
    4: "Domestic matters, property care, and emotional composure require thoughtful attention.",
    5: "Creativity, study, and thoughtful planning yield encouraging progress.",
    6: "Strong capacity to overcome obstacles, refine routines, and handle work responsibilities.",
    7: "Partnerships, travel, and diplomatic communication remain in focus.",
    8: "Exercise caution in finances, health routines, and long-term commitments; research thrives.",
    9: "Supportive for learning, spiritual reflection, elders' guidance, and purposeful travel.",
    10: "Career visibility, responsibility, and steady professional effort bring recognition.",
    11: "Gains, supportive alliances, and fulfillment of well-planned goals are favoured.",
    12: "Mindful budgeting, rest, reflection, and avoiding unnecessary haste bring peace.",
}

LAL_KITAB_REMEDIES = {
    "Sun": [
        "Avoid alcohol and non-vegetarian food on Sundays; respect elders and maintain integrity.",
        "Offer water to the rising Sun and donate wheat or jaggery to someone in need.",
    ],
    "Moon": [
        "Show kindness and respect to your mother and elder women.",
        "Keep a small silver article or drink water from a silver vessel for emotional calm.",
    ],
    "Mars": [
        "Cultivate patience, gentle speech, and cordial relations with siblings.",
        "Share sweet food or jaggery modestly with coworkers or neighbours.",
    ],
    "Mercury": [
        "Speak truthfully, keep promises, and organize financial records carefully.",
        "Care for green plants or feed green fodder to cows when convenient.",
    ],
    "Jupiter": [
        "Honor teachers, mentors, and sacred texts; wear clean, modest attire.",
        "Apply a subtle saffron or turmeric tilak and donate yellow lentils/turmeric on Thursdays.",
    ],
    "Venus": [
        "Maintain cleanliness, mutual respect in marriage, and avoid extravagance.",
        "Donate white rice, curd, or clean garments on Fridays.",
    ],
    "Saturn": [
        "Treat workers, subordinates, and the elderly with fairness and compassion.",
        "Offer mustard oil or black sesame/urad modestly on Saturdays and avoid dishonesty.",
    ],
    "Rahu": [
        "Keep a calm, grounded mind and avoid speculation or shortcuts.",
        "Keep a small solid silver item with you and maintain harmony with in-laws.",
    ],
    "Ketu": [
        "Practice humility, charity, and regular spiritual reflection.",
        "Feed dogs or donate a black-and-white blanket at a temple when guided.",
    ],
}

DETAILED_HOROSCOPE_SECTIONS = [
    ("Character", "Action-oriented and principled, you value autonomy in thought and work. Clear goals, integrity, and patience with others' pace help turn original ideas into lasting accomplishments."),
    ("Fortune & Satisfaction", "Steadiness comes from balancing high expectations with gratitude. Daily quiet reflection or meditation reduces restlessness and sharpens judgment."),
    ("Lifestyle", "Supportive companionship and a calm domestic rhythm strengthen your focus and help translate ambition into steady progress."),
    ("Career", "Roles combining structure, long-term vision, and responsibility suit you best. Avoid frequent impulsive job switches; choose paths with clear growth."),
    ("Business & Profession", "Banking, administration, education, advisory work, and disciplined enterprises align well with your temperament. Verify partners carefully before joint ventures."),
    ("Health", "Constitutional stamina is strong when supported by regular sleep, balanced meals, and stress management. Avoid self-medication without qualified advice."),
    ("Interests & Leisure", "You prefer meaningful company and restorative leisure over exhausting competition. Keep recreational habits strictly disciplined."),
    ("Love & Marriage", "Warmth, loyalty, and shared values sustain your relationships. Open communication prevents misunderstandings from lingering."),
    ("Finance", "Income grows steadily through structured work and well-researched investments. Avoid speculative risks or unverified shortcuts."),
    ("Education", "Focused study habits and minimal distractions unlock strong academic and research capability, supported by good memory."),
]
