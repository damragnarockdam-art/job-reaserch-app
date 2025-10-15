personnes = {'Walid': 'Maroc','Adam': 'France','Bob': 'USA',
            'Najat': 'Maroc','Charlie': 'France','David': 'Canada',
            'Farid': 'France','Eva': 'USA'
}
par_pays = {}

for personne, pays in personnes.items():
    if pays not in par_pays:
        par_pays[pays] = []   # créer une liste vide si le pays n'existe pas encore
    par_pays[pays].append(personne)

print(par_pays)

listkey=par_pays.keys()
listvaleur=par_pays.values()
print(listkey)
print(listvaleur)