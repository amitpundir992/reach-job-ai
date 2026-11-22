import { apiClient } from '../lib/api';

export interface LoginRequest {
  email: string;
  password: string;
}

export interface RegisterRequest {
  email: string;
  full_name: string;
  password: string;
}

export interface TokenResponse {
  access_token: string;
  refresh_token: string;
  token_type: string;
}

export interface User {
  id: string;
  email: string;
  full_name: string;
  is_active: boolean;
  is_verified: boolean;
  created_at: string;
}

class AuthService {
  private refreshToken: string | null = null;

  /**
   * Register a new user
   */
  async register(data: RegisterRequest): Promise<User> {
    const response = await apiClient.post<User>('/api/v1/auth/register', data);
    return response.data;
  }

  /**
   * Login user and store tokens
   */
  async login(data: LoginRequest): Promise<TokenResponse> {
    const response = await apiClient.post<TokenResponse>('/api/v1/auth/login', data);
    const tokens = response.data;
    
    // Store refresh token in memory (more secure than localStorage)
    this.refreshToken = tokens.refresh_token;
    
    return tokens;
  }

  /**
   * Logout user and clear tokens
   */
  async logout(): Promise<void> {
    try {
      if (this.refreshToken) {
        await apiClient.post('/api/v1/auth/logout', {
          refresh_token: this.refreshToken,
        });
      }
    } finally {
      this.refreshToken = null;
    }
  }

  /**
   * Refresh access token
   */
  async refreshAccessToken(): Promise<string | null> {
    if (!this.refreshToken) {
      return null;
    }

    try {
      const response = await apiClient.post<TokenResponse>('/api/v1/auth/refresh', {
        refresh_token: this.refreshToken,
      });
      
      const tokens = response.data;
      this.refreshToken = tokens.refresh_token; // Update with new refresh token
      
      return tokens.access_token;
    } catch (error) {
      this.refreshToken = null;
      throw error;
    }
  }

  /**
   * Get current user
   */
  async getCurrentUser(): Promise<User> {
    const response = await apiClient.get<User>('/api/v1/auth/me');
    return response.data;
  }

  /**
   * Get stored refresh token
   */
  getRefreshToken(): string | null {
    return this.refreshToken;
  }

  /**
   * Set refresh token (used after page reload)
   */
  setRefreshToken(token: string | null): void {
    this.refreshToken = token;
  }
}

export const authService = new AuthService();
