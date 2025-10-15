export interface Product {
  id: string;
  name: string;
  brand: string;
  price: number;
  originalPrice: number;
  specifications: {
    movement: string;
    caseMaterial: string;
    caseSize: number;
    waterResistance: string;
    strapMaterial: string;
    complications: string[];
  };
  images: string[];
  modelYear: number;
  inStock: boolean;
  featured: boolean;
  popularity: number;
  ratings: {
    average: number;
    count: number;
  };
}

export interface User {
  id: string;
  email: string;
  name: string;
  wishlist: string[];
  orders: string[];
  addresses: Address[];
  preferences: {
    favoriteBrands: string[];
    sizePref: number;
    stylePref: string[];
  };
}

export interface Address {
  id: string;
  street: string;
  city: string;
  state: string;
  country: string;
  zipCode: string;
  isDefault: boolean;
}

export interface Order {
  id: string;
  userId: string;
  products: {
    productId: string;
    quantity: number;
    price: number;
  }[];
  totalAmount: number;
  status: 'pending' | 'processing' | 'shipped' | 'delivered' | 'cancelled';
  shippingAddress: Address;
  paymentMethod: string;
  createdAt: Date;
  updatedAt: Date;
}