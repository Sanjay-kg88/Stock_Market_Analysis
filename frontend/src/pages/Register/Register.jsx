import React, { useState } from 'react';
import { useForm } from 'react-hook-form';
import { useNavigate, Link } from 'react-router-dom';
import { useAuth } from '../../context/AuthContext';

const Register = () => {
  const { register: registerHelper } = useAuth();
  const navigate = useNavigate();
  const [apiError, setApiError] = useState('');
  const [loading, setLoading] = useState(false);

  const { register, handleSubmit, watch, formState: { errors } } = useForm();
  const password = watch("password", "");

  const onSubmit = async (data) => {
    setApiError('');
    setLoading(true);
    try {
      await registerHelper(data.username, data.email, data.password);
      navigate('/', { replace: true });
    } catch (err) {
      setApiError(err);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="flex min-h-screen items-center justify-center bg-brand-bg px-4 py-12 text-brand-text sm:px-6 lg:px-8">
      {/* Background radial overlays */}
      <div className="absolute top-1/4 right-1/4 h-[500px] w-[500px] translate-x-1/2 -translate-y-1/2 rounded-full bg-brand-primary/10 blur-[100px]"></div>

      <div className="z-10 w-full max-w-md space-y-8 rounded-2xl border border-brand-border bg-brand-surface p-8 shadow-2xl backdrop-blur-md">
        <div>
          <div className="mx-auto flex h-12 w-12 items-center justify-center rounded-xl bg-brand-primary text-white font-extrabold text-2xl">
            V
          </div>
          <h2 className="mt-6 text-center text-2xl font-bold tracking-tight text-white">
            Register VOLATIQ Account
          </h2>
          <p className="mt-2 text-center text-xs text-brand-muted">
            Create an account to gain access to live India VIX tracking, advanced option analytics, and AI hedging indicators.
          </p>
        </div>

        {apiError && (
          <div className="rounded-lg bg-brand-danger/10 border border-brand-danger p-3 text-center text-xs text-brand-danger">
            {apiError}
          </div>
        )}

        <form className="mt-8 space-y-5" onSubmit={handleSubmit(onSubmit)}>
          <div className="space-y-4">
            <div>
              <label className="block text-xs font-semibold text-brand-muted mb-1.5">Username</label>
              <input
                type="text"
                {...register("username", { 
                  required: "Username is required",
                  minLength: { value: 3, message: "Username must be at least 3 characters" }
                })}
                placeholder="johndoe"
                className="w-full rounded-lg border border-brand-border bg-brand-bg px-4 py-2.5 text-xs text-brand-text outline-none focus:border-brand-primary focus:ring-1 focus:ring-brand-primary transition-colors"
              />
              {errors.username && (
                <span className="mt-1 block text-[10px] text-brand-danger">{errors.username.message}</span>
              )}
            </div>

            <div>
              <label className="block text-xs font-semibold text-brand-muted mb-1.5">Email Address</label>
              <input
                type="email"
                {...register("email", { 
                  required: "Email is required", 
                  pattern: { value: /^\S+@\S+$/i, message: "Invalid email address" } 
                })}
                placeholder="name@company.com"
                className="w-full rounded-lg border border-brand-border bg-brand-bg px-4 py-2.5 text-xs text-brand-text outline-none focus:border-brand-primary focus:ring-1 focus:ring-brand-primary transition-colors"
              />
              {errors.email && (
                <span className="mt-1 block text-[10px] text-brand-danger">{errors.email.message}</span>
              )}
            </div>

            <div>
              <label className="block text-xs font-semibold text-brand-muted mb-1.5">Password</label>
              <input
                type="password"
                {...register("password", { 
                  required: "Password is required",
                  minLength: { value: 6, message: "Password must be at least 6 characters" }
                })}
                placeholder="••••••••"
                className="w-full rounded-lg border border-brand-border bg-brand-bg px-4 py-2.5 text-xs text-brand-text outline-none focus:border-brand-primary focus:ring-1 focus:ring-brand-primary transition-colors"
              />
              {errors.password && (
                <span className="mt-1 block text-[10px] text-brand-danger">{errors.password.message}</span>
              )}
            </div>

            <div>
              <label className="block text-xs font-semibold text-brand-muted mb-1.5">Confirm Password</label>
              <input
                type="password"
                {...register("confirmPassword", { 
                  required: "Please confirm your password",
                  validate: (val) => val === password || "Passwords do not match"
                })}
                placeholder="••••••••"
                className="w-full rounded-lg border border-brand-border bg-brand-bg px-4 py-2.5 text-xs text-brand-text outline-none focus:border-brand-primary focus:ring-1 focus:ring-brand-primary transition-colors"
              />
              {errors.confirmPassword && (
                <span className="mt-1 block text-[10px] text-brand-danger">{errors.confirmPassword.message}</span>
              )}
            </div>
          </div>

          <div className="flex items-center">
            <input
              id="terms-conditions"
              type="checkbox"
              required
              className="h-4 w-4 rounded border-brand-border bg-brand-bg text-brand-primary focus:ring-brand-primary/20"
            />
            <label htmlFor="terms-conditions" className="ml-2 block text-[10px] text-brand-muted">
              I agree to the terms of service and risk disclosure statements.
            </label>
          </div>

          <div>
            <button
              type="submit"
              disabled={loading}
              className="flex w-full justify-center rounded-lg bg-brand-primary py-2.5 text-xs font-bold text-white hover:bg-brand-primary/95 focus:outline-none focus:ring-2 focus:ring-brand-primary disabled:opacity-50 transition-colors"
            >
              {loading ? 'Registering...' : 'Create Account'}
            </button>
          </div>
        </form>

        <div className="text-center text-xs text-brand-muted mt-4">
          Already registered?{' '}
          <Link to="/login" className="font-semibold text-brand-primary hover:underline">
            Sign in here
          </Link>
        </div>
      </div>
    </div>
  );
};

export default Register;
