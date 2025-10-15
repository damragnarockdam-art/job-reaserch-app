nbre=int(input("entrer un nombre entier:"))
mylist=[]
for i in range(1,nbre+1):
  if nbre % i == 0:
    mylist.append(i)
print(mylist)



