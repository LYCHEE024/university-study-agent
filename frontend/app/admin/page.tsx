"use client";

import { useState, useEffect } from "react";
import { useRouter } from "next/navigation";
import { useAuth } from "@/context/AuthContext";

const API_BASE_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

interface AdminUser {
  id: string;
  email: string | null;
  username: string;
  page_balance: number;
  total_pages_used: number;
  total_pages_purchased: number;
  is_admin: boolean;
  created_at: string;
}

interface PendingOrder {
  order_id: string;
  order_code: string;
  username: string;
  email: string | null;
  amount: number;
  pages: number;
  claimed_at: string | null;
  transaction_note: string | null;
}

export default function AdminPage() {
  const router = useRouter();
  const { user, loading: authLoading, token } = useAuth();
  const [users, setUsers] = useState<AdminUser[]>([]);
  const [loading, setLoading] = useState(true);
  const [addingFor, setAddingFor] = useState<string | null>(null);
  const [flash, setFlash] = useState<{ email: string; newBalance: number } | null>(null);
  const [confirmUser, setConfirmUser] = useState<AdminUser | null>(null);

  // Pending orders state
  const [pendingOrders, setPendingOrders] = useState<PendingOrder[]>([]);
  const [verifyingOrder, setVerifyingOrder] = useState<string | null>(null);
  const [verifiedFlash, setVerifiedFlash] = useState<string | null>(null);
  const [adminError, setAdminError] = useState<string | null>(null);

  // Auth guard - only redirect after auth is fully loaded
  const [authChecked, setAuthChecked] = useState(false);
  useEffect(() => {
    if (authLoading) return; // Still loading, wait
    if (!user || !user.is_admin) {
      router.replace("/");
    } else {
      setAuthChecked(true);
    }
  }, [authLoading, user, router]);

  // Fetch data
  useEffect(() => {
    if (user?.is_admin && token) {
      fetchUsers();
      fetchPendingOrders();
    }
  }, [user, token]);

  // Auto-refresh pending orders every 15s
  useEffect(() => {
    if (!user?.is_admin || !token) return;
    const interval = setInterval(fetchPendingOrders, 15000);
    return () => clearInterval(interval);
  }, [user, token]);

  const fetchUsers = async () => {
    try {
      const response = await fetch(`${API_BASE_URL}/api/admin/users`, {
        headers: { Authorization: `Bearer ${token}` },
      });
      if (response.ok) {
        const data = await response.json();
        setUsers(data.users);
      }
    } catch (error) {
      console.error("Failed to fetch users:", error);
    } finally {
      setLoading(false);
    }
  };

  const fetchPendingOrders = async () => {
    try {
      const response = await fetch(`${API_BASE_URL}/api/admin/orders/pending`, {
        headers: { Authorization: `Bearer ${token}` },
      });
      if (response.ok) {
        const data = await response.json();
        setPendingOrders(data.orders);
      }
    } catch (error) {
      console.error("Failed to fetch pending orders:", error);
    }
  };

  const verifyOrder = async (orderId: string) => {
    setVerifyingOrder(orderId);
    setAdminError(null);
    try {
      const response = await fetch(`${API_BASE_URL}/api/admin/orders/${orderId}/verify`, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          Authorization: `Bearer ${token}`,
        },
      });
      if (response.ok) {
        const data = await response.json();
        setPendingOrders((prev) => prev.filter((o) => o.order_id !== orderId));
        setUsers((prev) =>
          prev.map((u) =>
            u.email === data.user_email
              ? { ...u, page_balance: data.new_balance, total_pages_purchased: u.total_pages_purchased + data.pages_added }
              : u
          )
        );
        setVerifiedFlash(orderId);
        setTimeout(() => setVerifiedFlash(null), 3000);
      } else {
        const errData = await response.json().catch(() => null);
        setAdminError(errData?.detail || `Failed to verify order ${orderId}`);
      }
    } catch (error) {
      console.error("Failed to verify order:", error);
      setAdminError("Network error verifying order");
    } finally {
      setVerifyingOrder(null);
    }
  };

  const addPages = async (email: string) => {
    setAddingFor(email);
    setAdminError(null);
    try {
      const response = await fetch(`${API_BASE_URL}/api/admin/add-pages`, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          Authorization: `Bearer ${token}`,
        },
        body: JSON.stringify({ user_email: email, pages: 100 }),
      });
      if (response.ok) {
        const data = await response.json();
        setUsers((prev) =>
          prev.map((u) =>
            u.email === email ? { ...u, page_balance: data.new_balance, total_pages_purchased: u.total_pages_purchased + 100 } : u
          )
        );
        setFlash({ email, newBalance: data.new_balance });
        setTimeout(() => setFlash(null), 3000);
      } else {
        const errData = await response.json().catch(() => null);
        setAdminError(errData?.detail || `Failed to add pages for ${email}`);
      }
    } catch (error) {
      console.error("Failed to add pages:", error);
      setAdminError("Network error adding pages");
    } finally {
      setAddingFor(null);
    }
  };

  if (authLoading || !authChecked || !user?.is_admin) {
    return (
      <div className="min-h-screen bg-black flex items-center justify-center">
        <div className="text-white/50">Loading...</div>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-black">
      <div className="fixed inset-0 bg-gradient-to-br from-amber-900/20 via-black to-black pointer-events-none" />
      <div className="relative z-10 max-w-5xl mx-auto px-6 py-12">
        <h1 className="text-3xl font-bold text-white mb-2">Admin Panel</h1>
        <p className="text-white/50 mb-8">Manage users and page balances</p>

        {/* Error Banner */}
        {adminError && (
          <div className="mb-6 px-4 py-3 bg-red-500/10 border border-red-500/30 rounded-xl text-red-400 text-sm font-semibold flex items-center justify-between">
            <span>{adminError}</span>
            <button onClick={() => setAdminError(null)} className="text-red-400/70 hover:text-red-400 ml-4">
              &times;
            </button>
          </div>
        )}

        {/* Pending Orders Section */}
        {pendingOrders.length > 0 && (
          <div className="mb-8">
            <h2 className="text-xl font-semibold text-amber-400 mb-4 flex items-center gap-2">
              <span className="relative flex h-3 w-3">
                <span className="animate-ping absolute inline-flex h-full w-full rounded-full bg-amber-400 opacity-75"></span>
                <span className="relative inline-flex rounded-full h-3 w-3 bg-amber-500"></span>
              </span>
              Pending Orders ({pendingOrders.length})
            </h2>
            <div className="bg-amber-500/5 border border-amber-500/20 rounded-2xl overflow-hidden">
              <table className="w-full text-left">
                <thead>
                  <tr className="border-b border-amber-500/20 text-amber-400/70 text-sm">
                    <th className="px-6 py-3">Order Code</th>
                    <th className="px-6 py-3">User</th>
                    <th className="px-6 py-3">Email</th>
                    <th className="px-6 py-3 text-right">Amount</th>
                    <th className="px-6 py-3 text-right">Pages</th>
                    <th className="px-6 py-3">Claimed At</th>
                    <th className="px-6 py-3 text-right">Action</th>
                  </tr>
                </thead>
                <tbody>
                  {pendingOrders.map((order) => (
                    <tr key={order.order_id} className="border-b border-white/5 hover:bg-white/5 transition-colors">
                      <td className="px-6 py-4">
                        <span className="font-mono text-lg font-bold text-amber-400 bg-amber-500/10 px-3 py-1 rounded-lg">
                          {order.order_code}
                        </span>
                      </td>
                      <td className="px-6 py-4 text-white font-medium">{order.username}</td>
                      <td className="px-6 py-4 text-white/70 text-sm">{order.email || "-"}</td>
                      <td className="px-6 py-4 text-right text-amber-400 font-mono font-semibold">
                        ¥{order.amount}
                      </td>
                      <td className="px-6 py-4 text-right text-white/70 font-mono">{order.pages}</td>
                      <td className="px-6 py-4 text-white/40 text-sm">
                        {order.claimed_at ? new Date(order.claimed_at).toLocaleString() : "-"}
                      </td>
                      <td className="px-6 py-4 text-right">
                        <button
                          onClick={() => verifyOrder(order.order_id)}
                          disabled={verifyingOrder === order.order_id}
                          className="px-4 py-2 bg-green-500/20 hover:bg-green-500/30 text-green-400 text-sm rounded-lg border border-green-500/30 transition-colors disabled:opacity-40 disabled:cursor-not-allowed font-semibold"
                        >
                          {verifyingOrder === order.order_id ? "Verifying..." : "Verify"}
                        </button>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        )}

        {/* Users Table */}
        {loading ? (
          <div className="text-white/50">Loading users...</div>
        ) : (
          <div className="bg-white/5 border border-white/10 rounded-2xl overflow-hidden">
            <table className="w-full text-left">
              <thead>
                <tr className="border-b border-white/10 text-white/50 text-sm">
                  <th className="px-6 py-4">User</th>
                  <th className="px-6 py-4">Email</th>
                  <th className="px-6 py-4 text-right">Balance</th>
                  <th className="px-6 py-4 text-right">Used</th>
                  <th className="px-6 py-4 text-right">Purchased</th>
                  <th className="px-6 py-4">Joined</th>
                  <th className="px-6 py-4 text-right">Action</th>
                </tr>
              </thead>
              <tbody>
                {users.map((u) => (
                  <tr key={u.id} className="border-b border-white/5 hover:bg-white/5 transition-colors">
                    <td className="px-6 py-4 text-white font-medium">
                      {u.username}
                      {u.is_admin && (
                        <span className="ml-2 text-xs bg-amber-500/20 text-amber-400 px-2 py-0.5 rounded-full">
                          admin
                        </span>
                      )}
                    </td>
                    <td className="px-6 py-4 text-white/70 text-sm">{u.email || "-"}</td>
                    <td className="px-6 py-4 text-right">
                      <span
                        className={`font-mono font-bold ${
                          flash?.email === u.email
                            ? "text-green-400"
                            : u.page_balance > 0
                            ? "text-amber-400"
                            : "text-red-400"
                        }`}
                      >
                        {u.page_balance}
                      </span>
                      {flash?.email === u.email && (
                        <span className="ml-2 text-green-400 text-xs animate-pulse">+100</span>
                      )}
                    </td>
                    <td className="px-6 py-4 text-right text-white/50 font-mono text-sm">{u.total_pages_used}</td>
                    <td className="px-6 py-4 text-right text-white/50 font-mono text-sm">{u.total_pages_purchased}</td>
                    <td className="px-6 py-4 text-white/40 text-sm">
                      {new Date(u.created_at).toLocaleDateString()}
                    </td>
                    <td className="px-6 py-4 text-right">
                      <button
                        onClick={() => u.email && setConfirmUser(u)}
                        disabled={addingFor === u.email || !u.email}
                        className="px-3 py-1.5 bg-amber-500/20 hover:bg-amber-500/30 text-amber-400 text-sm rounded-lg border border-amber-500/30 transition-colors disabled:opacity-40 disabled:cursor-not-allowed"
                      >
                        {addingFor === u.email ? "Adding..." : "+ 100 pages"}
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>

      {/* Confirmation modal */}
      {confirmUser && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/70 backdrop-blur-sm">
          <div className="bg-zinc-900 border border-white/10 rounded-2xl p-6 max-w-sm w-full mx-4">
            <h3 className="text-white text-lg font-semibold mb-3">Confirm Top-Up</h3>
            <p className="text-white/70 text-sm mb-1">
              Add <span className="text-amber-400 font-bold">100 pages</span> to:
            </p>
            <p className="text-white font-medium mb-1">{confirmUser.username}</p>
            <p className="text-white/50 text-sm mb-4">{confirmUser.email}</p>
            <p className="text-red-400 text-sm mb-6">
              Have you verified the Alipay payment?
            </p>
            <div className="flex gap-3">
              <button
                onClick={() => setConfirmUser(null)}
                className="flex-1 px-4 py-2 bg-white/5 hover:bg-white/10 text-white/70 text-sm rounded-lg border border-white/10 transition-colors"
              >
                Cancel
              </button>
              <button
                onClick={() => {
                  if (confirmUser.email) {
                    addPages(confirmUser.email);
                    setConfirmUser(null);
                  }
                }}
                className="flex-1 px-4 py-2 bg-amber-500/20 hover:bg-amber-500/30 text-amber-400 text-sm rounded-lg border border-amber-500/30 transition-colors font-semibold"
              >
                Yes, Payment Verified
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
