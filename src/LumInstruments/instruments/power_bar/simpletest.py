from cyberpower_bar import CyberPowerBar

# Instantiate using SNMP interface and known IP address
pdu = CyberPowerBar("snmp", "10.13.35.46", community="private", version=1)

print("== CyberPowerBar Basic Test ==")
print(f"Number of outlets: {pdu.number_of_outlets}")

# Choose an outlet to test (1-based)
outlet = 4

try:
    print(f"\nChecking if outlet {outlet} is ON...")
    if pdu.is_outlet_on(outlet):
        print(f"Outlet {outlet} is currently ON.")
    else:
        print(f"Outlet {outlet} is currently OFF.")
    
    
    print(f"\nPower cycling outlet {outlet}...")
    #pdu.outlet_power_cycle(outlet)
    

    print("Test complete.")
    

except Exception as e:
    print(f"[ERROR] {e}")
