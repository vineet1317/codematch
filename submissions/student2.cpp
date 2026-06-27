// Name: Student 2
// Assignment: Dynamic Programming
// Date: Today
#include <iostream>
#include <vector>
#include <algorithm>

using namespace std;

// Function to find the max profit for the given bag size
int calculateMaxProfit(int maxWeight, vector<int>& itemWeights, vector<int>& itemProfits, int totalItems) {
    
    // Create a 2D memoization table to store intermediate results
    vector<vector<int>> memoTable(totalItems + 1, vector<int>(maxWeight + 1, 0));

    for (int currentItem = 1; currentItem <= totalItems; currentItem++) {
        for (int currentWeight = 1; currentWeight <= maxWeight; currentWeight++) {
            
            // Check if we can include this item in the bag
            if (itemWeights[currentItem - 1] <= currentWeight) {
                int includeProfit = itemProfits[currentItem - 1] + memoTable[currentItem - 1][currentWeight - itemWeights[currentItem - 1]];
                int excludeProfit = memoTable[currentItem - 1][currentWeight];
                memoTable[currentItem][currentWeight] = max(includeProfit, excludeProfit);
            } else {
                // Skip the item, it's too heavy
                memoTable[currentItem][currentWeight] = memoTable[currentItem - 1][currentWeight];
            }
        }
    }
    
    // Return the final cell which contains the answer
    return memoTable[totalItems][maxWeight];
}

int main() {
    // Setting up the test inputs for the assignment
    int bagCapacity = 50;
    int numItems = 3;
    
    vector<int> profitArray = {60, 100, 120};
    vector<int> weightArray = {10, 20, 30};
    
    int answer = calculateMaxProfit(bagCapacity, weightArray, profitArray, numItems);
    cout << "Maximum value: " << answer << "\n";
    
    return 0;
}