# Supply Chain Oracle - Setup Guide

## Overview
The Supply Chain Oracle is an AI-powered system that predicts shipment delays and optimizes maritime routes using real-time weather data and machine learning.

## Prerequisites

### System Requirements
- Python 3.8 or higher
- 4GB RAM minimum
- 1GB free disk space
- Internet connection for API calls

### Required Accounts
1. **OpenWeatherMap API** (Free tier available)
   - Sign up at: https://openweathermap.org/api
   - Get API key from your account dashboard

2. **Google Maps API** (Optional, for enhanced routing)
   - Sign up at: https://developers.google.com/maps
   - Enable Directions API and Maps JavaScript API

3. **Storm Glass API** (Optional, for marine weather)
   - Sign up at: https://stormglass.io/
   - Free tier available with limited requests

## Installation Steps

### 1. Clone or Download the Project
```bash
git clone <repository-url>
cd supply-chain-oracle