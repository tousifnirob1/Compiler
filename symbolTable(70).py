class SymbolInfo:
    def __init__(self, name, type_, size, dimension, line, address):
        self.name = name
        self.type = type_
        self.size = size
        self.dimension = dimension
        self.line = line
        self.address = address
        self.next = None  

class SymbolTable:
    def __init__(self, max_size=10):
        self.MAX = max_size
        self.table = [None] * self.MAX

    def getHashKey(self, name):
        return sum(ord(ch) for ch in name) % self.MAX

    def insert(self, name, type_, size, dimension, line, address):
        key = self.getHashKey(name)
        new_node = SymbolInfo(name, type_, size, dimension, line, address)

        if self.table[key] is None:
            self.table[key] = new_node
            print(f"Inserted {name} at index {key}")
        else:
            current = self.table[key]
            while current is not None:
                if current.name == name:
                    print(f"Error: Symbol '{name}' already exists!")
                    return
                if current.next is None:
                    break
                current = current.next
            current.next = new_node
            print(f"Inserted {name} at index {key} (chained)")

    def search(self, name):
        key = self.getHashKey(name)
        current = self.table[key]
        while current:
            if current.name == name:
                print(f"Found {name}: ({current.type}, {current.size}, {current.dimension}, {current.line}, {current.address})")
                return current
            current = current.next
        print(f"{name} not found")
        return None

    def delete(self, name):
        key = self.getHashKey(name)
        current = self.table[key]
        prev = None

        while current:
            if current.name == name:
                if prev:
                    prev.next = current.next
                else:
                    self.table[key] = current.next
                print(f"Deleted {name} from index {key}")
                return
            prev = current
            current = current.next

        print(f"{name} not found for deletion")

    def update(self, name, **kwargs):
        node = self.search(name)
        if node:
            for attr, value in kwargs.items():
                if hasattr(node, attr):
                    setattr(node, attr, value)
            print(f"Updated {name} -> {kwargs}")

    def show(self):
        print("\n========== SYMBOL TABLE ==========")
        print(f"{'Index':<6} {'Name':<10} {'Type':<10} {'Size':<6} {'Dim':<6} {'Line':<6} {'Address':<10}")
        print("-" * 60)

        for i in range(self.MAX):
            current = self.table[i]
            if current is None:
                print(f"{i:<6} {'-- Empty --':<10}")
            else:
                while current:
                    print(f"{i:<6} {current.name:<10} {current.type:<10} {current.size:<6} {current.dimension:<6} {current.line:<6} {current.address:<10}")
                    current = current.next
        print("==================================\n")


def main():
    st = SymbolTable(max_size=7)

    while True:
        print("\nSymbol Table Menu:")
        print("1. Insert")
        print("2. Search")
        print("3. Delete")
        print("4. Update")
        print("5. Show Table")
        print("6. Exit")

        choice = input("Enter your choice: ")

        if choice == "1":
            data = input("Enter tuple (name, type, size, dimension, line, address): ")
            try:
                name, type_, size, dimension, line, address = [x.strip() for x in data.split(",")]
                st.insert(name, type_, size, dimension, line, address)
            except:
                print("Invalid input! Please enter 6 values separated by commas.")

        elif choice == "2":
            name = input("Enter symbol name to search: ")
            st.search(name)

        elif choice == "3":
            name = input("Enter symbol name to delete: ")
            st.delete(name)

        elif choice == "4":
            name = input("Enter symbol name to update: ")
            node = st.search(name)
            if node:
                print("Enter new values (press Enter to skip):")
                new_type = input(f"Type [{node.type}]: ") or node.type
                new_size = input(f"Size [{node.size}]: ") or node.size
                new_dimension = input(f"Dimension [{node.dimension}]: ") or node.dimension
                new_line = input(f"Line [{node.line}]: ") or node.line
                new_address = input(f"Address [{node.address}]: ") or node.address

                st.update(name, type=new_type, size=new_size, dimension=new_dimension, line=new_line, address=new_address)

        elif choice == "5":
            st.show()

        elif choice == "6":
            print("Exiting program...")
            break

        else:
            print("Invalid choice! Try again.")


if __name__ == "__main__":
    main()
