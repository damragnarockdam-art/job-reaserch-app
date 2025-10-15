P = float(input("Entrer le poids du colis en kg : "))
H = float(input("Entrer la hauteur du colis en m : "))
Lo = float(input("Entrer la longueur du colis en m : "))
La = float(input("Entrer la largeur du colis en m : "))
D = float(input("Entrer la distance parcourue pour transporter le colis en km : "))

ppt = 100 

if P > 50:
    ppt = ppt + (20 * (P - 50))
elif (H > 1 or Lo > 1 or La > 1):
    ppt = ppt + 30
elif (D > 100):
    ppt = ppt + ppt * 0.15
    
print("Le prix à payer pour le transport est :", ppt)



