import {
  collection,
  doc,
  getDoc,
  getDocs,
  query,
  where,
  orderBy,
  limit,
  addDoc,
  updateDoc,
  deleteDoc,
  type QueryConstraint
} from 'firebase/firestore';
import { db } from './firebase';
import type { Product, User } from '../types/firebase';

// Products
export const getProducts = async (constraints: QueryConstraint[] = []) => {
  const q = query(collection(db, 'products'), ...constraints);
  const querySnapshot = await getDocs(q);
  return querySnapshot.docs.map(doc => ({
    id: doc.id,
    ...doc.data()
  })) as Product[];
};

export const getFeaturedProducts = () => {
  return getProducts([
    where('featured', '==', true),
    orderBy('popularity', 'desc'),
    limit(8)
  ]);
};

export const getProduct = async (id: string) => {
  const docRef = doc(db, 'products', id);
  const docSnap = await getDoc(docRef);
  
  if (!docSnap.exists()) {
    throw new Error('Product not found');
  }

  return {
    id: docSnap.id,
    ...docSnap.data()
  } as Product;
};

// Users
export const getUser = async (id: string) => {
  const docRef = doc(db, 'users', id);
  const docSnap = await getDoc(docRef);
  
  if (!docSnap.exists()) {
    throw new Error('User not found');
  }

  return {
    id: docSnap.id,
    ...docSnap.data()
  } as User;
};

export const updateUser = async (id: string, data: Partial<User>) => {
  const docRef = doc(db, 'users', id);
  await updateDoc(docRef, data);
};

export const addToWishlist = async (userId: string, productId: string) => {
  const user = await getUser(userId);
  if (!user.wishlist.includes(productId)) {
    await updateUser(userId, {
      wishlist: [...user.wishlist, productId]
    });
  }
};

export const removeFromWishlist = async (userId: string, productId: string) => {
  const user = await getUser(userId);
  await updateUser(userId, {
    wishlist: user.wishlist.filter(id => id !== productId)
  });
};