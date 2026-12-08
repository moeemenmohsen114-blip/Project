
Feature: Student Budget Tracker

  Scenario: User adds a valid expense
    Given the user has an available budget of 1000
    When the user adds an expense of 200
    Then the expense should be saved
    And the remaining budget should be 800

  Scenario: User exceeds spending limit
    Given the category limit is 500
    When the user adds an expense of 600
    Then the application should display a warning

  Scenario: User adds income
    Given the current balance is 1000
    When the user adds income of 500
    Then the balance should become 1500

  Scenario: User deletes a transaction
    Given a transaction exists
    When the user deletes that transaction
    Then the transaction should no longer appear

  Scenario: User restarts the application
    Given transactions have been saved
    When the application restarts
    Then the saved transactions should still exist
