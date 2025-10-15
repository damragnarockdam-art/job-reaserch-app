"""while True:
   nbre=int(input("saisir un nombre entier positif:"))
   if (nbre<0):
    print("saisir de nouveau un nombre entier positif")
   elif (nbre>=0):
     break
nbre=int(input("Entrer un entier :"))
cpte=0
for i in range(1,nbre+1):
    if i%2==0:
        cpte+=1
print(f"le nombre de valeurs paire et : {cpte}")"""


"""while True:
   nbre=int(input("saisir un nombre entier positif:"))
   if (nbre<0):
    print("saisir de nouveau un nombre entier positif")
   elif (nbre>=0):
     break
nbre=int(input("Entrer un entier :"))
chaine=str(nbre)
somme=0
for i in chaine:
    somme=somme+int(i)
print(somme)"""

while True:
   nbre=int(input("saisir un nombre entier positif:"))
   if (nbre<0):
    print("saisir de nouveau un nombre entier positif")
   elif (nbre>=0):
     break
chaine=str(nbre)
cpte=0
for i in chaine:
    cpte+=1
print(f"le nombre de chiffre : {cpte}")