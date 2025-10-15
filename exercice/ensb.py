A={i for i in range(10)}
x=4
B=set()
for element in A:
    if element !=x:
        B.add(element)
print(B)