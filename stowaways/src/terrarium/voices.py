"""Sentences. The pieces are written by hand, what they are about is decided by the lives they lead.
{x} = own word for a thing, {h} = own word for the held thing, {f} = name of the friend"""
# DATA FILE: the hand written sentences. Tuples are (lines for Clod, lines for Moss).
# export.py takes the first line of FIRST/AGAIN per event and the WORD/MISS/SEE/SKY groups for the C64.

FIRST = {
    'tasty': [('{x} can be eaten. this changes everything.', 'ate {x}. it was round and then it was gone.'), ('{x}: good.', 'ate {x}. will allow more {x}.')],
    'very_tasty': [('inside there was something better than outside. i think about this a lot.',), ('soft part inside. mine.',)],
    'feast': [('i did not know a day could taste like this.', 'full. fully full.'), ('ate everything. cannot move. perfect.', 'today was invented for this meal.')],
    'too_hard': [('{x} says no. there must be a trick.',), ('{x} is a stone that lies about it.',)],
    'yuck': [('tried to eat {x}. noted: do not.', 'not everything is food. i checked {x}.'), ('{x} is not food. rude.',)],
    'sick': [('the pretty {x} made the world turn. lying down now.',), ('{x} is bad. {x} knows what it did.',)],
    'hot': [('it glows, it is warm, it bites. i touched it. i would like to know why it dances.',), ('hot. HOT. who left this here.',)],
    'wet': [('the shiny ground is not ground.', 'put a hand in {x}. now i have a wet hand and a question.'), ('wet. betrayed.',)],
    'nut_fell': [('pushed {x} and it gave me something. does it know me?',), ('{x} drops things if you lean on it. so do i.',)],
    'leaves': [('{x} makes a sound like many small hands.',), ('scratched {x}. good scratching.',)],
    'hop': [('there is a green one that only knows up.',), ('almost had it.',)],
    'flutter': [('it flies like it forgot where it was going. me too, today.',), ('i will get the flying one. not today. some day.',)],
    'myself': [('there is someone in {x} who does everything i do. i waved first.', 'looked in {x}. it looked back as long as i did.'), ('another one of me in {x}. there is no room for that.',)],
    'ring': [('{x} answers when you ask. always the same answer. i like the answer.',), ('{x} goes ding. did it again. ding.',)],
    'boom': [('hit {x}. the whole island heard me.',), ('{x} is loud. excellent.',)],
    'music': [('{h} on {x} and then a rhythm came out. i was not finished being one thing and now i am two.',), ('made noise in a row. {f} came to look.',)],
    'rolled': [('pushed {x}. it went on without me.',), ('{x} runs away and then waits. good game.',)],
    'light': [('{x} holds a little bit of day.',), ('tiny sun. sat next to it.',)],
    'sea_sound': [('the sea is in {x}. the whole sea. i put it back carefully.',), ('{x} whispers. nobody asked it.',)],
    'smells_nice': [('smelled {x} until i forgot what i came for.',), ('{x}: smells like a nap in the sun.',)],
    'cuddle': [('it is warmer when there are two. i measured.', 'sat against {f}. no further questions.'), ('{f} is a good wall to lean on.', 'allowed {f} to be near.')],
    'gift_welcome': [('gave {h} to {f}. i have less now and it feels like more.',), ('put {h} in front of {f}. did not explain.',)],
    'gift_ignored': [('gave {h} to {f}. {f} looked at it for a long time.',), ('{f} does not understand {h}. more for me then.',)],
    'nut_open': [('{h} on {x}. IT OPENS. i have opened a thing. what else is closed?',), ('hit {x} with {h}. it gave up.',)],
    'fire_born': [('{h} against {x} and there was a small sun on the ground. i made that. i am still shaking.',), ('made a warm place. it is my warm place. {f} can come too.',)],
    'fire_fed': [('it eats {h}. it is grateful in light.',), ('gave the warm one a snack.',)],
    'pot_made': [('soft {h} became hard in the fire and now it can hold things. so can i.',), ('there is a thing now with an inside.',)],
    'pot_filled': [('carried the inside of one thing in the inside of another.',), ('pot has something in it now. good pot.',)],
    'jam_made': [('sweet, warm, slow. the best thing i have ever made. saved some for {f}. ate it.',), ('cooked. yes, me.',)],
    'fish_caught': [('moved {h} in the water and something silver came out. sorry, silver one.',), ('FISH.',)],
    'ripples': [('{h} in the water: circles, circles, circles. nobody told them to.',), ('poked the water. water did not mind.',)],
    'grilled': [('fire can make food into better food. who else knows this?',), ('grilled it. i am civilised now.',)],
    'planted': [('put a small thing in the ground. now we wait. i am bad at waiting. i will come look every day.',), ('buried it. forgot why. something is growing.',)],
    'watered': [('gave it water. it said nothing but it was a good nothing.',), ('it was thirsty. i know the feeling.',)],
    'drew': [('made lines in the sand. they are not food, not warm, not useful. i can not stop looking.',), ('left a mark. this beach is mine now.',)],
    'sparks': [('two of them together make a very short star.',), ('click click. tiny lightning.',)],
    'broke': [('{x} is in pieces. i said sorry to all of them.',), ('it was like that when i found it.',)],
    'stars': [('the dark is full of holes and light comes through. who made the holes?', 'counted stars. ran out of numbers. started again.'), ('lay on my back. the dark has crumbs in it.',)],
    'pretty': [('looked at {x} for no reason. good reason.',), ('nice colours. stayed.',)],
    'rain_song': [('the sky is touching everything at once.', 'rain has a rhythm if you stop walking.'), ('rain. sat under nothing on purpose.',)],
    'hums': [('{x} hums. it does not want anything. it only hums. i hummed back.',), ('{x} purrs. finally someone who understands.',)],
    'pictures': [('{x} has tiny flat worlds in it. i looked for us. not in there yet.',), ('{x} is good to sit on.',)],
    'fire_out': [('i put water on the warm one and it left. i did not mean to.',), ('fire off. dark again. hm.',)],
    'talked': [('made a sound at {f}. {f} made a sound back. i think we started something.',), ('{f} makes noises that mean things. trying it.',)],
    'together': [('walked where {f} walks. it is a different island from there.',), ('following {f}. for safety. of {f}.',)],
    'slept': [('closed my eyes and things happened anyway.',), ('slept. would sleep again.',)],
    'picked': [('took {x} with me. now the bush misses one and i have one.',), ('picked some. later-me will be happy.',)],
}

FIRST.update({
    'sang': [('a sound came out of me and then another one that belonged to it. how long was that in there?',), ('made a noise on purpose. several, in a row. it had a shape.',)],
    'duet': [('i sang and {f} sang and for a moment it was one thing with two mouths.',), ('{f} sang along. mostly right.',)],
    'sent': [('gave the sea a letter. it said nothing back. it is thinking.',), ('threw it in the water. it swims. i do not. fair.',)],
    'empty': [('looked in the bottle. there is nobody in it any more.',), ('empty bottle. still a good bottle.',)],
})

LETTER = [('the sea brought a letter from {a}: "{t}". i do not know who {a} is. i answered in my head.', '"{t}", says {a}, from the other side of the water. there is an other side.'),
          ('mail. {a} says "{t}". i have notes.', 'letter from {a}: "{t}". sat on it, for warmth. kept the words.')]
BACK = [('the sea gave me back my own words, from day {n}: "{t}". i was so new.', 'found a letter by me: "{t}". day {n}. i would write it differently today. or the same.'),
        ('my own letter came back. "{t}". day {n}. the sea could not handle it.',)]
FROM_FRIEND = [('a letter in the sand: "{t}". it is from {f}. {f} was next to me the whole time.',), ('sea mail from {f}, who lives here: "{t}". efficient.',)]
SONG = [('made one that i want to keep. {f}, listen.', 'today\'s song is a little sad in the middle and then it is not.', 'there is a song that only works with rain. i wrote the rain part.'), ('new song. it is about me.', 'sang the new one twice. nobody asked. everybody should.')]
STYLE = [('{f} sings one of mine. {f} thinks i did not notice.', 'i took a piece of the song of {f} and put it in mine. now it is also about {f}.'), ('stole a bit of the song of {f}. improved it.', '{f} sings my song. wrong, but with feeling.')]

AGAIN = {
    'feast': [('ate so well that i forgave the rain.', 'dinner note: yes.'), ('feast. nap. in that order.',)],
    'music': [('played {x} again. there was an end this time, almost on purpose.',), ('concert tonight. entry: free. leaving: also free.',)],
    'stars': [('same stars. i checked. one of them moved, i will report.',), ('stars again. they are always on time.',)],
    'drew': [('another drawing. this one looks like how {f} walks.', 'drew something. it is about today.'), ('art. do not step on it.',)],
    'cuddle': [('{f} is warm in the exact shape of {f}.',), ('leaned. was leaned on.',)],
    'gift_welcome': [('found {h}, thought of {f}, walked all the way back.',), ('brought {f} a thing. do not tell anyone.',)],
    'fire_born': [('fire again. i do not shake any more. i miss the shaking a little.',), ('lit the evening.',)],
    'sick': [('i knew about {x}. i ate {x}. knowing is not the same as doing.',), ('{x} again. in my defence: no.',)],
    'rain_song': [('rain on the big leaves is lower than rain on the small ones.',), ('wet but interested.',)],
    'myself': [('visited the one in {x}. still there. good.',), ('checked {x}. still handsome.',)],
    'fish_caught': [('waited until the water forgot me.',), ('fish. a professional.',)],
    'jam_made': [('jam day.',), ('jam. i cooked. {f} watched. correct.',)],
    'broke': [('broke {x}. i thought it would sound different this time.',), ('gravity did it.',)],
}

SURPRISE = [('i was sure {x} would do the usual. it did not. good. i was getting comfortable.', 'wrong about {x}. wrote it down inside.'), ('{x} did something new. suspicious.', 'thought i knew {x}. fine. watching it now.')]
LEARNED = [('it works every time now: {h} and {x}. i no longer hope, i know. it is quieter.',), ('{h}, then {x}. easy. i was always good at this.',)]
WORD = [('we both say "{x}" now and both mean the same thing. there is a bridge where there was no bridge.', '{f} said "{x}" and i looked at the right thing. nobody taught us that.'), ('"{x}". {f} finally says it properly.', 'said "{x}". {f} understood. took long enough.')]
MISHEARD = [('i said "{x}". {f} heard something else. we stood there, both a bit alone.',), ('{f} said a word. i went the wrong way with great confidence.',)]
WISH = [('dreamt of {h} and {x}, together. never tried it. tomorrow.', 'idea in the dark: {h} on {x}. what if.'), ('slept on it. plan: {h}, {x}. no reason given.', 'dream said: {h} on {x}. the dream is in charge today.')]
SEE = [('something new on the island. i call it "{x}". it has not said what it calls me.',), ('new thing. "{x}". circled it twice.',)]
SKY = [('something fell out of the sky, softly, like it was handed to us. who are you?',), ('sky dropped a thing. more of this please.',)]
LIKED = [('someone i can not see liked what i said. i looked up for a while.',), ('i am being appreciated from far away. as expected.',)]
TAUGHT = [('a voice from outside said "{x}". i am keeping it.',), ('the big voice said "{x}". fine, i can say that too.',)]
LONELY = [('{f} is somewhere. somewhere is big.', 'said a word to nobody. nobody is a bad listener.'), ('not looking for {f}. just walking in every direction.',)]
SEASON = {
    'spring': [('green came back and nobody made a speech about it. so: welcome back, green.',), ('it smells like lunch is growing.',)],
    'summer': [('the light stays longer. i stay with it.',), ('warm stones season.',)],
    'autumn': [('the trees let go of everything and look fine.',), ('nuts are falling. best season. no discussion.',)],
    'winter': [('everything is white and holds its breath. i also hold mine, to help.',), ('cold. closed. come back later.',)],
}
EVENING = [('day {d}. i know {n} things that i did not know when i was new.', 'day {d}. today most things did what i expected. i miss being wrong a little.', 'day {d}. if you add up all the small things it was a big day.'),
           ('day {d}: ate, slept, judged.', 'day {d}. {f} was fine. do not quote me.', 'day {d}. the island is still in the right place. checked.')]
BIRTH = [('hello? there is a me. and there is a not-me, and it is green.',), ('woke up. did not ask for this. there is sun though.',)]
